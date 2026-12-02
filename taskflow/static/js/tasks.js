(function () {
  'use strict';

  var api = window.TaskFlowApi;
  var modal = document.getElementById('task-modal');
  var form = document.getElementById('task-form');
  var confirmBox = document.getElementById('confirm-dialog');

  if (!api || !modal || !form || !confirmBox) { return; }


  var heading = document.getElementById('task-modal-title');
  var taskIdInput = document.getElementById('task-id');
  var formError = document.getElementById('task-form-error');
  var saveButton = document.getElementById('task-save');
  var confirmText = document.getElementById('confirm-text');
  var confirmDelete = document.getElementById('confirm-delete');

  var FIELD_IDS = {
    title: 'task-title',
    category: 'task-category',
    deadline_date: 'task-deadline-date',
    deadline_time: 'task-deadline-time',
    description: 'task-description',
    priority: 'task-priority',
    status: 'task-status'
  };

  var FIELD_ALIASES = { deadline: 'deadline_date' };

  var pendingDeleteId = null;


  function openDialog(dialog) {
    if (typeof dialog.showModal === 'function') { dialog.showModal(); }
    else { dialog.setAttribute('open', ''); }
  }

  function closeDialog(dialog) {
    if (typeof dialog.close === 'function') { dialog.close(); }
    else { dialog.removeAttribute('open'); }
  }

  function field(name) {
    return document.getElementById(FIELD_IDS[name]);
  }


  function clearErrors() {
    var slots = form.querySelectorAll('[data-error-for]');
    for (var i = 0; i < slots.length; i++) {
      slots[i].textContent = '';
      slots[i].hidden = true;
    }
    Object.keys(FIELD_IDS).forEach(function (name) {
      field(name).removeAttribute('aria-invalid');
    });
    formError.textContent = '';
    formError.hidden = true;
  }

  function showFieldErrors(fields, message) {
    var general = [];
    var firstInvalid = null;

    Object.keys(fields).forEach(function (key) {
      var name = FIELD_ALIASES[key] || key;
      var slot = form.querySelector('[data-error-for="' + name + '"]');
      var input = FIELD_IDS[name] ? field(name) : null;

      if (slot && input) {
        slot.textContent = String(fields[key]);
        slot.hidden = false;
        input.setAttribute('aria-invalid', 'true');
        if (!firstInvalid) { firstInvalid = input; }
      } else {
        general.push(String(fields[key]));   
      }
    });

    var parts = [];
    if (message) { parts.push(message); }
    parts = parts.concat(general);
    if (parts.length) {
      formError.textContent = parts.join(' ');
      formError.hidden = false;
    }

    if (firstInvalid) { firstInvalid.focus(); }
  }

  function setSaving(isSaving) {
    saveButton.disabled = isSaving;
    saveButton.textContent = isSaving ? 'Saving...' : 'Save Task';
  }


  function openCreate() {
    form.reset();                     
    taskIdInput.value = '';
    clearErrors();
    setSaving(false);
    heading.textContent = 'Add New Task';
    openDialog(modal);
    field('title').focus();
  }


  function openEdit(id) {
    api.get('/api/tasks/' + encodeURIComponent(id)).then(function (result) {
      if (!result.ok) { return; }    

      var task = result.data && result.data.task;
      if (!task) {
        api.showMessage('Could not load this task. Please try again.', 'error');
        return;
      }

      form.reset();
      clearErrors();
      setSaving(false);
      heading.textContent = 'Edit Task';
      taskIdInput.value = task.id;

      var parts = String(task.deadline || '').split(' ');

      field('title').value = task.title || '';
      field('category').value = task.category || '';
      field('deadline_date').value = parts[0] || '';
      field('deadline_time').value = parts[1] || '';
      field('description').value = task.description || '';
      field('priority').value = task.priority || 'Medium';
      field('status').value = task.status || 'Pending';

      openDialog(modal);
      field('title').focus();
    });
  }


  form.addEventListener('submit', function (event) {
    event.preventDefault();
    clearErrors();

    var id = taskIdInput.value;

    var payload = {
      title: field('title').value.trim(),
      category: field('category').value,
      deadline_date: field('deadline_date').value,
      description: field('description').value,
      priority: field('priority').value,
      status: field('status').value
    };
    if (field('deadline_time').value) {
      payload.deadline_time = field('deadline_time').value;
    }

    setSaving(true);

    var request = id
      ? api.put('/api/tasks/' + encodeURIComponent(id), payload)
      : api.post('/api/tasks', payload);

    request.then(function (result) {
      setSaving(false);

      if (result.ok) {
        closeDialog(modal);
        window.location.reload();                      
      } else if (!result.handled) {
        showFieldErrors(result.fields, result.error);   
      }
    }).catch(function () {
      setSaving(false);
      api.showMessage('Something went wrong. Please try again.', 'error');
    });
  });


  function askDelete(id, title) {
    pendingDeleteId = id;
    confirmText.textContent = 'Delete "' + title + '"? This cannot be undone.';
    openDialog(confirmBox);
  }

  confirmDelete.addEventListener('click', function () {
    if (!pendingDeleteId) { return; }

    var id = pendingDeleteId;
    pendingDeleteId = null;
    closeDialog(confirmBox);

    api.del('/api/tasks/' + encodeURIComponent(id)).then(function (result) {
      if (result.ok) { window.location.reload(); }
    });
  });


  function completeTask(id, button) {
    button.disabled = true;          

    api.post('/api/tasks/' + encodeURIComponent(id) + '/complete').then(function (result) {
      if (result.ok) {
        window.location.reload();
      } else {
        button.disabled = false;     
      }
    });
  }


  document.addEventListener('click', function (event) {
    var closer = event.target.closest('[data-close]');
    if (closer) {
      var dialog = closer.closest('dialog');
      if (dialog) { closeDialog(dialog); }
      return;
    }

    var button = event.target.closest('[data-action]');
    if (!button) { return; }

    var action = button.getAttribute('data-action');
    var id = button.getAttribute('data-task-id');

    if (action === 'add-task') { openCreate(); }
    else if (action === 'edit-task') { openEdit(id); }
    else if (action === 'delete-task') { askDelete(id, button.getAttribute('data-task-title') || 'this task'); }
    else if (action === 'complete-task') { completeTask(id, button); }
  });
})();
