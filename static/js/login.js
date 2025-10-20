function validateLoginForm() {
    const username = document.getElementById('username').value.trim();
    const password = document.getElementById('password').value;
    const errorMessages = document.getElementById('errorMessages');
    errorMessages.innerHTML = ''; // Clear previous errors

    if (!username) {
        errorMessages.innerHTML = '<p class="error">Username is required</p>';
        return false;
    }
    if (!password) {
        errorMessages.innerHTML = '<p class="error">Password is required</p>';
        return false;
    }
    // Validate email format
    var emailPattern = /^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$/;
    if (!emailPattern.test(username)) {
        errorMessages.innerHTML += '<p class="error">Please enter a valid email address.</p>';
        return false;
    }

    // Validate password length
    if (password.length < 8) {
        errorMessages.innerHTML += '<p class="error">Password must be at least 8 characters long.</p>';
        return false;
    }
    return true;
};