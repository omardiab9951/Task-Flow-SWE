(function () {
  'use strict';

  var LOGIN_URL = '/login';

  var MESSAGES = {
    network: 'Could not reach the server. Please check your connection and try again.',
    server: 'Something went wrong on the server. Please try again.',
    notFound: 'This item was not found.',
    csrf: 'Your page security check failed. The page will reload.'
  };

  var toastTimer = null;


  function getCsrfToken() {
    var meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.getAttribute('content') : '';
  }


  function showMessage(text, type) {
    var old = document.getElementById('tf-toast');
    if (old) { old.remove(); }

    var toast = document.createElement('div');
    toast.id = 'tf-toast';
    toast.className = 'toast alert alert-' + (type || 'info');
    toast.setAttribute('role', 'alert');
    toast.textContent = text;   

    var host = document.querySelector('dialog[open]') || document.body;
    host.appendChild(toast);

    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { toast.remove(); }, 6000);
  }


  function hasKeys(obj) {
    return !!obj && typeof obj === 'object' && Object.keys(obj).length > 0;
  }

  function makeResult(ok, status, data, error, fields, handled) {
    return { ok: ok, status: status, data: data, error: error, fields: fields, handled: handled };
  }

  function redirectToLogin() {
    window.location.href = LOGIN_URL;
  }


  function handleResponse(status, data) {
    var error = (data && typeof data.error === 'string') ? data.error : '';
    var fields = (data && hasKeys(data.fields)) ? data.fields : {};

    if (status >= 200 && status < 300 && data !== null) {
      return makeResult(true, status, data, '', {}, false);
    }

    if (status === 401) {
      redirectToLogin();
      return makeResult(false, 401, data, error, {}, true);
    }

    if (status === 400 && hasKeys(fields)) {
      return makeResult(false, 400, data, error, fields, false);
    }

    if (status === 400) {
      showMessage(MESSAGES.csrf, 'error');
      setTimeout(function () { window.location.reload(); }, 1500);
      return makeResult(false, 400, data, error, {}, true);
    }

    if (status === 404) {
      showMessage(error || MESSAGES.notFound, 'error');
      return makeResult(false, 404, data, error, {}, true);
    }

    showMessage(MESSAGES.server, 'error');
    return makeResult(false, status, data, error, {}, true);
  }


  function request(method, url, body) {
    var options = {
      method: method,
      credentials: 'same-origin',          
      headers: { 'Accept': 'application/json' }
    };

    if (method !== 'GET') {
      options.headers['X-CSRFToken'] = getCsrfToken();
    }

    if (body !== undefined) {
      options.headers['Content-Type'] = 'application/json';
      options.body = JSON.stringify(body);
    }

    return fetch(url, options).then(function (response) {
      if (response.redirected && response.url.indexOf(LOGIN_URL) !== -1) {
        redirectToLogin();
        return makeResult(false, 401, null, '', {}, true);
      }

      return response.json()
        .catch(function () { return null; })      
        .then(function (data) { return handleResponse(response.status, data); });
    }, function () {
      showMessage(MESSAGES.network, 'error');
      return makeResult(false, 0, null, '', {}, true);
    });
  }


  window.TaskFlowApi = {
    get: function (url) { return request('GET', url); },
    post: function (url, body) { return request('POST', url, body); },
    put: function (url, body) { return request('PUT', url, body); },
    del: function (url) { return request('DELETE', url); },
    showMessage: showMessage,
    getCsrfToken: getCsrfToken
  };
})();
