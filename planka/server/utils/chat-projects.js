const DIRECT_PROJECT_PREFIX = '__direct_chat__:';

const normalizeEmail = (value) => (value || '').toString().trim().toLowerCase();

const normalizeUsersApiBase = () => {
  const raw = (sails.config.custom.usersApiUrl || '').toString().trim();
  if (!raw) {
    return null;
  }

  return raw.replace(/\/+$/, '');
};

const buildGroupProjectName = (chatId, name, members) => {
  const trimmedName = (name || '').toString().trim();
  const fallback = members.slice(0, 2).join(' & ') || `Chat ${chatId}`;
  const value = trimmedName || fallback;
  return value.slice(0, 128);
};

const buildDirectProjectName = (chatId) => `${DIRECT_PROJECT_PREFIX}${chatId}`.slice(0, 128);

const isDirectProjectName = (name) =>
  (name || '').toString().toLowerCase().startsWith(DIRECT_PROJECT_PREFIX);

const buildExternalAvatar = (url) => {
  const normalized = (url || '').toString().trim();
  if (!normalized) {
    return null;
  }

  return {
    external: true,
    url: normalized,
    thumbnailUrls: {
      cover180: normalized,
    },
  };
};

const fetchUsersProfiles = async (emails) => {
  const usersApiBase = normalizeUsersApiBase();
  const normalizedEmails = _.uniq((emails || []).map(normalizeEmail).filter(Boolean));

  if (!usersApiBase || normalizedEmails.length === 0) {
    return {};
  }

  try {
    const response = await fetch(`${usersApiBase}/users/email`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        users: normalizedEmails,
      }),
    });

    if (!response.ok) {
      return {};
    }

    const data = await response.json();
    const users = Array.isArray(data.users) ? data.users : [];

    return users.reduce((result, user) => {
      const email = normalizeEmail(user.email);
      if (!email) {
        return result;
      }

      return {
        ...result,
        [email]: {
          email,
          name: (user.username || '').toString().trim(),
          avatarUrl: (user.avatar || '').toString().trim(),
        },
      };
    }, {});
  } catch (error) {
    sails.log.warn('Unable to fetch users profiles for chat sync', error);
    return {};
  }
};

const fetchFriendAliases = async (email) => {
  const usersApiBase = normalizeUsersApiBase();
  const normalizedEmail = normalizeEmail(email);
  if (!usersApiBase || !normalizedEmail) {
    return {};
  }

  try {
    const response = await fetch(`${usersApiBase}/users/${encodeURIComponent(normalizedEmail)}/friends`);
    if (!response.ok) {
      return {};
    }

    const data = await response.json();
    const friends = Array.isArray(data.friends) ? data.friends : [];

    return friends.reduce((result, friend) => {
      const friendEmail = normalizeEmail(friend.email);
      const alias = (friend.username || '').toString().trim();
      if (!friendEmail || !alias) {
        return result;
      }

      return {
        ...result,
        [friendEmail]: alias,
      };
    }, {});
  } catch (error) {
    sails.log.warn('Unable to fetch friend aliases for chat naming', error);
    return {};
  }
};

const buildDirectChatDisplayName = (memberEmails, currentUserEmail, friendAliases, userByEmail) => {
  const normalizedMembers = _.uniq((memberEmails || []).map(normalizeEmail).filter(Boolean));
  const normalizedCurrentUserEmail = normalizeEmail(currentUserEmail);
  const otherEmail =
    normalizedMembers.find((email) => email !== normalizedCurrentUserEmail) || normalizedMembers[0];

  if (!otherEmail) {
    return 'Чат';
  }

  const friendAlias = friendAliases[otherEmail];
  if (friendAlias) {
    return `Чат с ${friendAlias}`.slice(0, 128);
  }

  const otherName = (userByEmail[otherEmail]?.name || '').toString().trim();
  if (otherName) {
    return `Чат с ${otherName}`.slice(0, 128);
  }

  return `Чат с ${otherEmail.split('@')[0] || otherEmail}`.slice(0, 128);
};

module.exports = {
  DIRECT_PROJECT_PREFIX,
  normalizeEmail,
  buildGroupProjectName,
  buildDirectProjectName,
  isDirectProjectName,
  buildExternalAvatar,
  fetchUsersProfiles,
  fetchFriendAliases,
  buildDirectChatDisplayName,
};
