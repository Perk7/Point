/*
  Internal endpoint: sync chat snapshot to Planka project/board/memberships.
*/

const MAX_USERNAME_LENGTH = 64;
const MIN_USERNAME_LENGTH = 3;
const DEFAULT_BOARD_POSITION = 65536;

const {
  normalizeEmail,
  buildGroupProjectName,
  buildDirectProjectName,
  buildExternalAvatar,
  fetchUsersProfiles,
} = require('../../../../utils/chat-projects');

const sanitizeUsername = (value, fallback = 'user') => {
  const raw = (value || '').toString().trim().toLowerCase();
  const cleaned = raw
    .replace(/\s+/g, '_')
    .replace(/[^a-z0-9._-]/g, '')
    .replace(/^[._-]+|[._-]+$/g, '');

  let base = cleaned || fallback;
  if (base.length < MIN_USERNAME_LENGTH) {
    base = `${fallback}_${Date.now().toString(36)}`;
  }

  return base.slice(0, MAX_USERNAME_LENGTH);
};

const makeUsernameWithSuffix = (base, suffix) => {
  if (!suffix) {
    return base.slice(0, MAX_USERNAME_LENGTH);
  }

  const suffixPart = `_${suffix}`;
  const maxBaseLength = MAX_USERNAME_LENGTH - suffixPart.length;
  const safeBase = base.slice(0, Math.max(maxBaseLength, MIN_USERNAME_LENGTH));

  return `${safeBase}${suffixPart}`;
};

const buildBoardName = (chatId) => `Main [${chatId}]`.slice(0, 128);

const ensureUserProfile = async (user, profile) => {
  const values = {};

  const profileName = (profile?.name || '').toString().trim();
  if (profileName && profileName !== user.name) {
    values.name = profileName;
  }

  const nextAvatar = buildExternalAvatar(profile?.avatarUrl);
  if (!_.isEqual(user.avatar || null, nextAvatar)) {
    values.avatar = nextAvatar;
  }

  if (Object.keys(values).length === 0) {
    return user;
  }

  const { user: updatedUser } = await User.qm.updateOne(user.id, values);
  return updatedUser || user;
};

const ensureUserByEmail = async (email, profile, req) => {
  let user = await User.qm.getOneByEmail(email);

  if (user) {
    return ensureUserProfile(user, profile);
  }

  const profileName = (profile?.name || '').toString().trim();
  const fallbackName = profileName || email.split('@')[0] || 'user';
  const preferredUsername = sanitizeUsername(fallbackName, fallbackName);

  for (let i = 0; i < 100; i += 1) {
    const candidateUsername = makeUsernameWithSuffix(preferredUsername, i);

    try {
      user = await sails.helpers.users.createOne
        .with({
          values: {
            email,
            name: fallbackName,
            username: candidateUsername,
            isSsoUser: true,
            role: User.Roles.BOARD_USER,
          },
          actorUser: User.INTERNAL,
          request: req,
        })
        .intercept('emailAlreadyInUse', 'emailAlreadyInUse')
        .intercept('usernameAlreadyInUse', 'usernameAlreadyInUse');

      return ensureUserProfile(user, profile);
    } catch (error) {
      if (error === 'usernameAlreadyInUse') {
        // try next suffix
      } else if (error === 'emailAlreadyInUse') {
        user = await User.qm.getOneByEmail(email);
        if (user) {
          return ensureUserProfile(user, profile);
        }
      } else {
        throw error;
      }
    }
  }

  throw new Error(`Unable to ensure user for email: ${email}`);
};

module.exports = {
  inputs: {
    chatId: {
      type: 'string',
      required: true,
    },
    name: {
      type: 'string',
      allowNull: true,
    },
    members: {
      type: 'json',
      required: true,
    },
    adminEmail: {
      type: 'string',
      allowNull: true,
    },
    isGroup: {
      type: 'boolean',
      required: true,
    },
    projectId: {
      type: 'string',
      allowNull: true,
    },
    boardId: {
      type: 'string',
      allowNull: true,
    },
  },

  exits: {
    invalidData: {
      responseType: 'unprocessableEntity',
    },
  },

  async fn(inputs) {
    const memberEmails = _.uniq((inputs.members || []).map(normalizeEmail).filter(Boolean));

    if (memberEmails.length === 0) {
      throw 'invalidData';
    }

    const actorEmail = memberEmails.includes(normalizeEmail(inputs.adminEmail))
      ? normalizeEmail(inputs.adminEmail)
      : memberEmails[0];

    const profilesByEmail = await fetchUsersProfiles(memberEmails);

    const usersByEmail = {};
    // eslint-disable-next-line no-restricted-syntax
    for (const email of memberEmails) {
      // eslint-disable-next-line no-await-in-loop
      usersByEmail[email] = await ensureUserByEmail(email, profilesByEmail[email], this.req);
    }

    const actorUser = usersByEmail[actorEmail];
    const projectName = inputs.isGroup
      ? buildGroupProjectName(inputs.chatId, inputs.name, memberEmails)
      : buildDirectProjectName(inputs.chatId);

    let project = null;
    if (inputs.projectId) {
      project = await Project.qm.getOneById(inputs.projectId);
    }

    if (!project) {
      ({ project } = await sails.helpers.projects.createOne.with({
        values: {
          type: Project.Types.PRIVATE,
          name: projectName,
          description: null,
        },
        actorUser,
        request: this.req,
      }));
    } else if (project.name !== projectName) {
      ({ project } = await Project.qm.updateOne(project.id, {
        name: projectName,
      }));
    }

    let board = null;
    if (inputs.boardId) {
      board = await Board.qm.getOneById(inputs.boardId);
      if (board && board.projectId !== project.id) {
        board = null;
      }
    }

    if (!board) {
      ({ board } = await sails.helpers.boards.createOne.with({
        values: {
          project,
          position: DEFAULT_BOARD_POSITION,
          name: buildBoardName(inputs.chatId),
        },
        actorUser,
        request: this.req,
      }));
    }

    const targetUserIds = memberEmails.map((email) => usersByEmail[email].id);
    const targetUserIdsSet = new Set(targetUserIds);

    const currentMemberships = await BoardMembership.qm.getByBoardId(board.id);
    const currentMembershipByUserId = {};
    currentMemberships.forEach((membership) => {
      currentMembershipByUserId[membership.userId] = membership;
    });

    // eslint-disable-next-line no-restricted-syntax
    for (const userId of targetUserIds) {
      if (!currentMembershipByUserId[userId]) {
        const user = await User.qm.getOneById(userId, { withDeactivated: false });

        if (user) {
          try {
            // eslint-disable-next-line no-await-in-loop
            await sails.helpers.boardMemberships.createOne.with({
              values: {
                board,
                user,
                role: BoardMembership.Roles.EDITOR,
                canComment: null,
              },
              project,
              actorUser,
              request: this.req,
            });
          } catch (error) {
            if (error !== 'userAlreadyBoardMember') {
              throw error;
            }
          }
        }
      }
    }

    // eslint-disable-next-line no-restricted-syntax
    for (const membership of currentMemberships) {
      if (!targetUserIdsSet.has(membership.userId)) {
        // eslint-disable-next-line no-await-in-loop
        const user = await User.qm.getOneById(membership.userId);

        if (user) {
          // eslint-disable-next-line no-await-in-loop
          await sails.helpers.boardMemberships.deleteOne.with({
            record: membership,
            user,
            project,
            board,
            actorUser,
            request: this.req,
          });
        }
      }
    }

    return {
      item: {
        chatId: inputs.chatId,
        isGroup: inputs.isGroup,
        projectId: project.id,
        boardId: board.id,
      },
    };
  },
};
