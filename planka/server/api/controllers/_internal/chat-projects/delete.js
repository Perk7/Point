/*
  Internal endpoint: delete chat-linked board/project in Planka.
*/

const pickActorUser = async (project, board) => {
  if (project) {
    const projectManagers = await ProjectManager.qm.getByProjectId(project.id);
    // eslint-disable-next-line no-restricted-syntax
    for (const manager of projectManagers) {
      // eslint-disable-next-line no-await-in-loop
      const user = await User.qm.getOneById(manager.userId, { withDeactivated: false });
      if (user) {
        return user;
      }
    }
  }

  if (board) {
    const memberships = await BoardMembership.qm.getByBoardId(board.id);
    // eslint-disable-next-line no-restricted-syntax
    for (const membership of memberships) {
      // eslint-disable-next-line no-await-in-loop
      const user = await User.qm.getOneById(membership.userId, { withDeactivated: false });
      if (user) {
        return user;
      }
    }
  }

  const users = await User.qm.getAll({
    isDeactivated: false,
  });

  return users[0] || null;
};

module.exports = {
  inputs: {
    chatId: {
      type: 'string',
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

  async fn(inputs) {
    let board = null;
    if (inputs.boardId) {
      board = await Board.qm.getOneById(inputs.boardId);
    }

    let project = null;
    if (inputs.projectId) {
      project = await Project.qm.getOneById(inputs.projectId);
    } else if (board) {
      project = await Project.qm.getOneById(board.projectId);
    }

    if (!board && !project) {
      return {
        item: {
          chatId: inputs.chatId,
          deleted: true,
        },
      };
    }

    const actorUser = await pickActorUser(project, board);
    if (!actorUser) {
      return {
        item: {
          chatId: inputs.chatId,
          deleted: true,
        },
      };
    }

    if (board && project) {
      await sails.helpers.boards.deleteOne.with({
        record: board,
        project,
        actorUser,
        request: this.req,
      });
    }

    if (project) {
      try {
        await sails.helpers.projects.deleteOne.with({
          record: project,
          actorUser,
          request: this.req,
        });
      } catch (error) {
        if (error !== 'mustNotHaveBoards') {
          throw error;
        }
      }
    }

    return {
      item: {
        chatId: inputs.chatId,
        deleted: true,
      },
    };
  },
};
