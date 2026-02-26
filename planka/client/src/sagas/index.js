/*!
 * Copyright (c) 2024 PLANKA Software GmbH
 * Licensed under the Fair Use License: https://github.com/plankanban/planka/blob/master/LICENSE.md
 */

import { call, put, select } from 'redux-saga/effects';

import loginSaga from './login';
import coreSaga from './core';
import selectors from '../selectors';
import actions from '../actions';
import { setAccessToken, getAccessToken } from '../utils/access-token-storage';

export default function* rootSaga() {
  // 1. Try to restore SSO token from URL (?ssoAccessToken=...) and persist it.
  try {
    const currentUrl = new URL(window.location.href);
    const ssoAccessToken = currentUrl.searchParams.get('ssoAccessToken');

    if (ssoAccessToken) {
      yield call(setAccessToken, ssoAccessToken);

      // Remove token from URL after persisting it.
      currentUrl.searchParams.delete('ssoAccessToken');
      window.history.replaceState(null, '', currentUrl.toString());
    }
  } catch (e) {
    // Ignore URL parsing/storage errors.
  }

  // 2. Resolve access token from Redux first, then from storage.
  let accessToken = yield select(selectors.selectAccessToken);

  if (!accessToken) {
    accessToken = getAccessToken();
  }

  // Keep Redux auth state in sync with token restored from URL/cookie/storage.
  // Without this, early API requests can be sent with "Bearer null".
  if (accessToken) {
    yield put(actions.authenticate.success(accessToken));
  }

  // 3. If still no token, start regular login flow.
  if (!accessToken) {
    yield call(loginSaga);
  }

  // 4. Initialize main application.
  yield call(coreSaga);
}
