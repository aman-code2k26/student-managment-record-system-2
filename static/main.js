/*
 * Student Management System — client-side helpers.
 *
 *  - Asks for confirmation before deleting a student.
 *  - Validates numeric/percentage fields on the add & edit form
 *    before the form can be submitted.
 */

"use strict";

function showFormError(message) {
  var box = document.getElementById("form-error");
  if (box) {
    box.textContent = message;
  }
}

function validateStudentForm(form) {
  var percentageField = form.elements["percentage"];
  var marksField = form.elements["marks"];
  var phoneField = form.elements["phone"];

  if (phoneField && phoneField.value.trim() !== "" &&
      !/^[0-9]{10}$/.test(phoneField.value.trim())) {
    showFormError("Phone number must be exactly 10 digits.");
    return false;
  }

  if (percentageField && percentageField.value.trim() !== "") {
    var percentageText = percentageField.value.trim();

    if (!/^\d+(\.\d{1,2})?$/.test(percentageText)) {
      showFormError("Percentage must be a number.");
      return false;
    }

    if (Number(percentageText) > 100) {
      showFormError("Percentage cannot be greater than 100.");
      return false;
    }
  }

  if (marksField && marksField.value.trim() !== "" &&
      !/^\d+$/.test(marksField.value.trim())) {
    showFormError("Marks must be whole numbers.");
    return false;
  }

  showFormError("");
  return true;
}

document.addEventListener("DOMContentLoaded", function () {
  var form = document.getElementById("student-form");

  if (form) {
    form.addEventListener("submit", function (event) {
      if (!validateStudentForm(form)) {
        event.preventDefault();
      }
    });
  }

  // Confirm before deleting a student (the server re-checks as well).
  document.querySelectorAll("form.delete-form").forEach(function (deleteForm) {
    deleteForm.addEventListener("submit", function (event) {
      var roll = deleteForm.getAttribute("data-roll");
      var message = 'Delete student "' + roll + '"?\n' +
                    "The record will be removed permanently.";
      if (!window.confirm(message)) {
        event.preventDefault();
      }
    });
  });
});
