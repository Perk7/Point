/*
  SSO login endpoint for embedding Planka
  Expects query param `token` (application token). Will call external
  verification endpoint (configured by `sails.config.custom.appTokenVerifyUrl`)
  and then find-or-create a Planka user and perform normal access token/session
  creation via existing helper `sails.helpers.accessTokens.handleSteps`.

  Usage (iframe): /planka/sso?token=<appToken>&redirect=%2F
*/

const { getRemoteAddress } = require('../../../utils/remote-address');

const MAX_USERNAME_LENGTH = 64;
const MIN_USERNAME_LENGTH = 3;

const normalizeEmail = (value) => (value || '').trim().toLowerCase();
const normalizeChatId = (value) => (value || '').toString().trim();
const buildChatBoardName = (chatId) => `Main [${chatId}]`.slice(0, 128);

const buildBasePathUrl = (basePath, suffix) => {
  const normalizedBase = (basePath || '/').replace(/\/+$/, '') || '/';
  const normalizedSuffix = suffix.startsWith('/') ? suffix : `/${suffix}`;
  return normalizedBase === '/' ? normalizedSuffix : `${normalizedBase}${normalizedSuffix}`;
};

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

const LANGUAGE_ALIASES = {
  en: 'en-US',
  eng: 'en-US',
  'en-us': 'en-US',
  en_us: 'en-US',
  ru: 'ru-RU',
  rus: 'ru-RU',
  'ru-ru': 'ru-RU',
  ru_ru: 'ru-RU',
};

const normalizeSsoLanguage = (value) => {
  const raw = (value || '').toString().trim().toLowerCase();

  if (!raw) {
    return null;
  }

  const canonicalRaw = raw.replace(/_/g, '-');
  const alias = LANGUAGE_ALIASES[canonicalRaw] || LANGUAGE_ALIASES[raw];

  if (alias) {
    return alias;
  }

  return User.LANGUAGES.find((language) => language.toLowerCase() === canonicalRaw) || null;
};

module.exports = {
  inputs: {},

  exits: {},

  async fn() {
    const req = this.req;
    const res = this.res;
    const uiBaseUrl =
      sails.config.custom.clientBaseUrl || sails.config.custom.baseUrl || 'http://localhost:3000';

    const token = req.query.token || (req.body && req.body.token);
    const requestedChatId = normalizeChatId(req.query.chatId || (req.body && req.body.chatId));
    const requestedLanguage = normalizeSsoLanguage(
      req.query.language ||
        req.query.lang ||
        req.query.lng ||
        (req.body && (req.body.language || req.body.lang || req.body.lng)),
    );

    // Determine deployment base path from request:
    //   /planka/sso      -> /
    //   /app/planka/sso  -> /app
    // This keeps redirects inside the same mounted prefix.
    const ssoPath = (req.path || req.url || '').split('?')[0];
    const pathMatch = ssoPath.match(/^(.*)\/planka\/sso$/);
    const basePath = pathMatch ? pathMatch[1] || '/' : '/';

    // By default, after SSO we redirect into Planka UI root (basePath),
    // and never back to the host application page that embeds this iframe.
    let redirectPath = basePath;

    // If caller provided ?redirect=..., only honor it when it stays
    // within Planka basePath to avoid recursive iframe redirects.
    if (typeof req.query.redirect === 'string' && req.query.redirect.trim() !== '') {
      try {
        const url = new URL(req.query.redirect, uiBaseUrl);

        if (url.pathname.startsWith(basePath)) {
          redirectPath = url.pathname + url.search + url.hash;
        }
      } catch (e) {
        // Ignore malformed redirect and fall back to basePath
      }
    }

    if (!token) {
      return res.status(400).json({ code: 'E_BAD_REQUEST', message: 'Missing token' });
    }

    sails.log.info(`[SSO] Received token: ${token.substring(0, 50)}...`);
    sails.log.info(`[SSO] Token type check...`);

    const verifyUrl = sails.config.custom.appTokenVerifyUrl || 'http://localhost:8001/planka/verify';

    if (!verifyUrl) {
      sails.log.error('SSO verify URL is not configured');
      return res.status(500).json({ code: 'E_INTERNAL', message: 'SSO not configured' });
    }

    let verified;
    try {
      const fetch = global.fetch || require('undici').fetch;
      sails.log.info(`[SSO] Calling verify URL: ${verifyUrl}`);
      const verifyResp = await fetch(verifyUrl, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ token }),
      });

      sails.log.info(`[SSO] Verify response status: ${verifyResp.status}`);
      
      if (!verifyResp.ok) {
        const errorText = await verifyResp.text();
        sails.log.warn(`SSO verify endpoint returned ${verifyResp.status}: ${errorText}`);
        return res.status(401).json({ code: 'E_UNAUTHORIZED', message: 'Invalid token' });
      }

      verified = await verifyResp.json();
      sails.log.info(`[SSO] Verified response: ${JSON.stringify(verified)}`);
    } catch (err) {
      sails.log.error('Error calling SSO verify endpoint:', err);
      return res.status(500).json({ code: 'E_INTERNAL', message: 'SSO verification failed' });
    }

    // Expected shape: { status: true, user: { email, username, is_admin? } }
    if (!verified || !verified.status || !verified.user || !verified.user.email) {
      return res.status(401).json({ code: 'E_UNAUTHORIZED', message: 'Invalid token' });
    }

    const email = normalizeEmail(verified.user.email);
    const providedName = (verified.user.name || verified.user.username || '').toString().trim();
    const fallbackName = email.split('@')[0] || 'User';
    const name = providedName || fallbackName;
    const preferredUsername = sanitizeUsername(verified.user.username || fallbackName, fallbackName);

    const remoteAddress = getRemoteAddress(req);

    let user = await User.qm.getOneByEmail(email).catch((e) => {
      sails.log.error('Error finding user by email during SSO:', e);
      return null;
    });

    if (!user) {
      // Create SSO user record with conflict-safe username generation.
      try {
        let newUser = null;

        for (let i = 0; i < 100; i += 1) {
          const candidateUsername = makeUsernameWithSuffix(preferredUsername, i);

          try {
            newUser = await sails.helpers.users.createOne
              .with({
                values: {
                  email,
                  name,
                  username: candidateUsername,
                  language: requestedLanguage,
                  isSsoUser: true,
                  role: User.Roles.BOARD_USER,
                },
                actorUser: User.INTERNAL,
                request: req,
              })
              .intercept('emailAlreadyInUse', 'emailAlreadyInUse')
              .intercept('usernameAlreadyInUse', 'usernameAlreadyInUse');

            break;
          } catch (createError) {
            if (createError === 'usernameAlreadyInUse') {
              continue;
            }

            if (createError === 'emailAlreadyInUse') {
              newUser = await User.qm.getOneByEmail(email);
              break;
            }

            throw createError;
          }
        }

        if (!newUser) {
          throw new Error('Failed to allocate unique username for SSO user');
        }

        user = newUser;
      } catch (e) {
        sails.log.error('Error creating SSO user:', e);
        return res.status(500).json({ code: 'E_INTERNAL', message: 'Unable to create user' });
      }
    }

    if (requestedLanguage && user.language !== requestedLanguage) {
      try {
        ({ user } = await User.qm.updateOne(user.id, {
          language: requestedLanguage,
        }));
      } catch (e) {
        sails.log.error('Error updating SSO user language:', e);
      }
    }

    // If iframe caller passes ?chatId=..., try to open the board linked to this chat.
    // Chat sync names board as "Main [<chatId>]".
    if (requestedChatId) {
      try {
        const chatBoardName = buildChatBoardName(requestedChatId);
        const chatBoard = await Board.findOne({
          name: chatBoardName,
        });

        if (chatBoard) {
          const membership = await BoardMembership.qm.getOneByBoardIdAndUserId(chatBoard.id, user.id);
          if (membership) {
            redirectPath = buildBasePathUrl(basePath, `/boards/${chatBoard.id}`);
          }
        }
      } catch (e) {
        sails.log.error('Error resolving chat board for SSO redirect:', e);
      }
    }

    // Optionally авто‑принять условия для SSO‑пользователей,
    // если включен флаг окружения SSO_AUTO_ACCEPT_TERMS.
    const autoAcceptTerms = process.env.SSO_AUTO_ACCEPT_TERMS === 'true';

    if (autoAcceptTerms && !user.termsSignature) {
      try {
        const termsSignature = sails.hooks.terms.getSignatureByUserRole(user.role);

        await User.updateOne({ id: user.id }).set({
          termsSignature,
          termsAcceptedAt: new Date().toISOString(),
        });

        // Обновляем локальный объект пользователя, чтобы helper увидел подпись
        user.termsSignature = termsSignature;
      } catch (e) {
        sails.log.error('Error auto-accepting terms for SSO user:', e);
      }
    }

    let accessToken;

    // Use existing helper to create access token / session
    try {
      // For SSO initiated from external apps (possibly in iframes) we avoid
      // setting an http-only token on the pending session because many browsers
      // will block third-party cookies in iframes. The accept-terms flow can
      // work using the `pendingToken` parameter instead.
      const result = await sails.helpers.accessTokens.handleSteps.with({
        user,
        remoteAddress,
        request: req,
        response: res,
        withHttpOnlyToken: false,
      });

      accessToken = result && result.item;
    } catch (err) {
      sails.log.error('Error creating planka session during SSO:', err);

      // If terms acceptance is required, redirect into the UI so user can accept them.
      // Depending on how Sails wraps helper exits, `err.raw` may be either:
      // - the inner object: { pendingToken, termsType, message, step }
      // - or wrapped: { termsAcceptanceRequired: { ... } }
      const acceptanceError =
        (err.raw && err.raw.termsAcceptanceRequired) ||
        (err.raw && err.raw.pendingToken && err.raw.step === 'accept-terms' && err.raw);

      if (acceptanceError) {
        const pending = acceptanceError.pendingToken;
        const termsType = acceptanceError.termsType || '';
        const url = new URL(redirectPath, uiBaseUrl);

        url.searchParams.set('pendingToken', pending);
        if (termsType) {
          url.searchParams.set('termsType', termsType);
        }
        if (requestedLanguage) {
          url.searchParams.set('lng', requestedLanguage);
        }

        return res.redirect(url.toString());
      }

      // Attempt to surface known errors
      if (err.raw) return res.status(403).json(err.raw);
      return res.status(500).json({ code: 'E_INTERNAL', message: 'Unable to create session' });
    }

    // Если получили accessToken (без шага принятия условий),
    // добавляем его в redirect URL как ssoAccessToken, чтобы клиент сохранил его в cookie.
    if (accessToken) {
      try {
        const url = new URL(redirectPath, uiBaseUrl);

        url.searchParams.set('ssoAccessToken', accessToken);
        if (requestedLanguage) {
          url.searchParams.set('lng', requestedLanguage);
        }

        return res.redirect(url.toString());
      } catch (e) {
        sails.log.error('Error building SSO redirect URL with access token:', e);
      }
    }

    // Redirect into planka UI (preserves query fragment)
    try {
      const url = new URL(redirectPath, uiBaseUrl);
      if (requestedLanguage) {
        url.searchParams.set('lng', requestedLanguage);
      }
      return res.redirect(url.toString());
    } catch (e) {
      sails.log.error('Error building final SSO redirect URL:', e);
      return res.redirect(redirectPath);
    }
  },
};
