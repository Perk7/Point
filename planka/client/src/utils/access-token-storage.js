/*!
 * Copyright (c) 2024 PLANKA Software GmbH
 * Licensed under the Fair Use License: https://github.com/plankanban/planka/blob/master/LICENSE.md
 */

import Cookies from 'js-cookie';
import { jwtDecode } from 'jwt-decode';

import Config from '../constants/Config';

const ACCESS_TOKEN_SESSION_KEY = `${Config.ACCESS_TOKEN_KEY}:session`;

const isEmbeddedContext = () => {
  try {
    return window.self !== window.top;
  } catch (error) {
    return true;
  }
};

const getSessionToken = () => {
  try {
    return window.sessionStorage.getItem(ACCESS_TOKEN_SESSION_KEY);
  } catch (error) {
    return null;
  }
};

const setSessionToken = (value) => {
  try {
    window.sessionStorage.setItem(ACCESS_TOKEN_SESSION_KEY, value);
  } catch (error) {
    // Ignore storage write errors (privacy mode / blocked storage).
  }
};

const removeSessionToken = () => {
  try {
    window.sessionStorage.removeItem(ACCESS_TOKEN_SESSION_KEY);
  } catch (error) {
    // Ignore storage cleanup errors.
  }
};

export const setAccessToken = (accessToken) => {
  const { exp } = jwtDecode(accessToken);
  const expires = new Date(exp * 1000);
  const embedded = isEmbeddedContext();
  const isHttps = window.location.protocol === 'https:';

  const sameSite = embedded && isHttps ? 'none' : 'strict';
  const secure = isHttps || sameSite === 'none';

  Cookies.set(Config.ACCESS_TOKEN_KEY, accessToken, {
    expires,
    secure,
    sameSite,
  });

  Cookies.set(Config.ACCESS_TOKEN_VERSION_KEY, Config.ACCESS_TOKEN_VERSION, {
    expires,
  });

  setSessionToken(accessToken);
};

export const removeAccessToken = () => {
  Cookies.remove(Config.ACCESS_TOKEN_KEY);
  Cookies.remove(Config.ACCESS_TOKEN_VERSION_KEY);
  removeSessionToken();
};

export const getAccessToken = () => {
  let accessToken = Cookies.get(Config.ACCESS_TOKEN_KEY) || getSessionToken();
  const accessTokenVersion = Cookies.get(Config.ACCESS_TOKEN_VERSION_KEY);

  if (Cookies.get(Config.ACCESS_TOKEN_KEY) && accessTokenVersion !== Config.ACCESS_TOKEN_VERSION) {
    removeAccessToken();
    accessToken = undefined;
  }

  return accessToken;
};
