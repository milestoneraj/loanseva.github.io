// Update Gender Based on Initial Selection
function updateGender() {
    const initial = document.getElementById('initial').value;
    const maleRadio = document.getElementById('male');
    const femaleRadio = document.getElementById('female');
    const otherRadio = document.getElementById('other');

    if (initial === 'Mr.') {
        maleRadio.checked = true;
        femaleRadio.checked = false;
        otherRadio.checked = false;
    } else if (initial === 'Ms.' || initial === 'Mrs.') {
        maleRadio.checked = false;
        femaleRadio.checked = true;
        otherRadio.checked = false;
    } else {
        maleRadio.checked = false;
        femaleRadio.checked = false;
        otherRadio.checked = false;
    }
}

// Validate Form Before Submission
function validateForm() {
    const dob = new Date(document.getElementById('dob').value);
    const today = new Date();
    let age = today.getFullYear() - dob.getFullYear();
    const month = today.getMonth() - dob.getMonth();
    if (month < 0 || (month === 0 && today.getDate() < dob.getDate())) {
        age--;
    }

    if (age < 18) {
        alert('Customer must be at least 18 years old.');
        return false;
    }

    // Validate PIN code (must be 6 alphanumeric characters)
    const pin = document.getElementById('pin').value.trim();
    if (!/^[a-zA-Z0-9]{6}$/.test(pin)) {
        alert('PIN code must contain 6 alphanumeric characters.');
        return false;
    }

    // Remove any spaces from PIN
    document.getElementById('pin').value = pin.replace(/\s+/g, '');

    // Validate that fields contain only characters (no digits or special characters)
    const textFields = ['firstName', 'lastName', 'middleName', 'country', 'state', 'city'];
    for (const fieldId of textFields) {
        const field = document.getElementById(fieldId).value.trim();
        if (/[^a-zA-Z\s]/.test(field)) {
            alert(`${fieldId} should contain only alphabetic characters.`);
            return false;
        }
    }

    // Guardian relationship check
    const guardianName = document.getElementById('guardianName').value.trim();
    const relationship = document.getElementById('relationship').value;
    if (guardianName !== '' && relationship === '') {
        alert('If guardian name is provided, relationship must also be provided.');
        return false;
    }

    // Validate phone number (10 digits, no non-digit characters)
    const phone = document.getElementById('phone').value.trim();
    if (phone.length !== 10) {
        alert('10 digit phone number must be entered');
        return false;
    }

    const emailField = document.getElementById('email');
    let email = emailField.value.trim();

    // Remove spaces
    email = email.replace(/\s+/g, '');

    // Regular expression for basic email validation
const emailPattern = /^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$/;
    // Check if the email matches the pattern
    if (emailPattern.test(email)) {
        emailField.value = email; // Set the cleaned and validated email back to the field
        emailField.classList.remove('invalid');
        emailField.classList.add('valid');
    } else {
        emailField.classList.remove('valid');
        emailField.classList.add('invalid');
        isValid = false;
    }

    return true;
}

// Add event listener to ensure phone input only accepts digits and is 10 characters long
document.getElementById('phone').addEventListener('input', function() {
    this.value = this.value.replace(/[^0-9]/g, '').slice(0, 10); // Only allow 10 digits
});

// Fetch existing phone numbers from customers collection for duplication check
async function checkPhoneDuplication() {
    const phone = document.getElementById('phone').value;
    const response = await fetch(`/check-phone?phone=${phone}`);
    const data = await response.json();
    if (data.exists) {
        alert('Phone number already exists. Please use a different number.');
        return false;
    }
    return true;
}

// Add event listener to form submit to validate and handle duplicate phone
document.getElementById('registrationForm').addEventListener('submit', async function(event) {
    event.preventDefault(); // Prevent default form submission

    const isValid = validateForm();
    if (!isValid) return false;

    const isPhoneUnique = await checkPhoneDuplication();
    if (!isPhoneUnique) return false;

    this.submit(); // Submit the form if validation passes
});

// Referrer ID validation and auto-population of Referred By
document.getElementById('referrerID').addEventListener('blur', async function() {
    const referrerId = this.value.trim();
    if (referrerId) {
        const response = await fetch(`/fetch-referrer?id=${referrerId}`);
        const data = await response.json();
        if (data.exists) {
            document.getElementById('referrerName').value = data.referredByName;
        } else {
            alert('Invalid Referrer ID. Please enter a valid customer ID.');
        }
    }
});


function displayCustomerFileName(input) {
    const fileNameSpan = document.getElementById('file-name'); // Targeting the correct span by ID
    if (input.files && input.files[0]) {
        fileNameSpan.textContent = input.files[0].name; // Display the selected file name
    } else {
        fileNameSpan.textContent = 'No file chosen';
    }
}

function uploadID() {
    const form = document.getElementById('registrationForm');
    const customer_id = document.getElementById('customer_id').value; // Get the value of customer_id
    const firstName = document.getElementById('firstName').value;
    const lastName = document.getElementById('lastName').value;

    // Concatenate firstName and lastName with a space
    const fullName = firstName + ' ' + lastName;
    const formData = new FormData(form);
    const fileInput = form.querySelector('input[type="file"]'); // Get the file input element
    const file = fileInput.files[0]; // Get the selected file

    // Check if the file size exceeds 150KB
    if (file.size > 150 * 1024) {
        document.getElementById(`upload-status`).textContent = 'File size exceeds 150KB';
        document.getElementById(`upload-status`).style.color = 'red';
        return; // Prevent the file from being uploaded
    }

    // Add the customer_id to the FormData object
    formData.append('customer_id', customer_id);
    formData.append('customer_name', fullName);

    // Prevent default form submission
    event.preventDefault();

    fetch('/uploadID', {
        method: 'POST',
        body: formData
    })
    .then(response => {
        if (response.ok) {
            document.getElementById(`upload-status`).textContent = 'File uploaded successfully';
            document.getElementById(`upload-status`).style.color = 'green';

        } else {
            return response.text().then(text => {
                document.getElementById(`upload-status`).textContent = text;
                document.getElementById(`upload-status`).style.color = 'red';
            });
        }
    })
    .catch(error => {
        document.getElementById(`upload-status`).textContent = 'Error uploading file';
        document.getElementById(`upload-status`).style.color = 'red';
    });
}