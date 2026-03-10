/*!
 * Copyright (c) 2024 PLANKA Software GmbH
 * Licensed under the Fair Use License: https://github.com/plankanban/planka/blob/master/LICENSE.md
 */

export const DIRECT_PROJECT_PREFIX = '__direct_chat__:';

export const isDirectChatProjectName = (name) =>
  (name || '').toString().toLowerCase().startsWith(DIRECT_PROJECT_PREFIX);

export const getOtherDirectChatUserId = (directChatUserIds, currentUserId) => {
  const ids = Array.isArray(directChatUserIds) ? directChatUserIds.filter(Boolean) : [];
  if (ids.length === 0) {
    return null;
  }

  return ids.find((id) => id !== currentUserId) || ids[0] || null;
};

