
document.querySelectorAll('input[name="discount"]').forEach(function(input) {
    input.addEventListener('focus', function() {
        if (this.value === '0.00') {
            this.value = '';
        }
    });

    input.addEventListener('blur', function() {
        if (this.value === '') {
            this.value = '0.00';
        }
    });
});

document.querySelectorAll('input[name="amount_paid"]').forEach(function(input) {
    input.addEventListener('focus', function() {
        if (this.value === '0.00') {
            this.value = '';
        }
    });

    input.addEventListener('blur', function() {
        if (this.value === '') {
            this.value = '0.00';
        }
    });
});

        document.querySelectorAll('[name="discount"]').forEach(function(input) {
            input.addEventListener('focus', function() {
                if (parseFloat(this.value) === 0.00) {
                    this.value = '';
                }
            });

            input.addEventListener('blur', function() {
                if (this.value === '') {
                    this.value = '0.00';
                } else {
                    this.value = parseFloat(this.value).toFixed(2);
                }
            });

            input.addEventListener('input', function() {
                this.value = this.value.replace(/[^0-9.]/g, '');
                if (this.value.split('.').length > 2) {
                    this.value = this.value.replace(/\.+$/, "");
                }
            });
        });

            document.querySelectorAll('[name="amount_paid"]').forEach(function(input) {
            input.addEventListener('focus', function() {
                if (parseFloat(this.value) === 0.00) {
                    this.value = '';
                }
            });

            input.addEventListener('blur', function() {
                if (this.value === '') {
                    this.value = '0.00';
                } else {
                    this.value = parseFloat(this.value).toFixed(2);
                }
            });

            input.addEventListener('input', function() {
                this.value = this.value.replace(/[^0-9.]/g, '');
                if (this.value.split('.').length > 2) {
                    this.value = this.value.replace(/\.+$/, "");
                }
            });
        });
// Event listeners for form submission and confirmation buttons
document.querySelectorAll('.processPaymentBtn').forEach(button => {
    button.addEventListener('click', function() {
        const loanIndex = this.getAttribute('data-loan-index');
        validateForm(loanIndex);
    });
});

document.getElementById('confirmBtn').addEventListener('click', confirm);
document.getElementById('cancelBtn').addEventListener('click', closeConfirmationPopup);

// Function to validate form and show confirmation popup
function validateForm(index) {
    const paymentAmount = parseFloat(document.getElementById(`amount_paid_${index}`).value) || 0;
    const amountToPayIncludingPrincipal = parseFloat(document.querySelector(`#loan_table_${index} .full-amount-to-pay`).textContent.replace('₹', '')) || 0;
    const discount = parseFloat(document.getElementById(`discount_${index}`).value) || 0;

    if (paymentAmount < 0 || discount < 0) {
        alert('Please fill in all required fields with valid values.');
        return false;
    }

    if (paymentAmount > amountToPayIncludingPrincipal) {
        alert('Payment amount cannot be greater than the amount to pay including principal.');
        return false;
    }

    if (discount > amountToPayIncludingPrincipal) {
        alert('Discount cannot be greater than the payment amount.');
        return false;
    }

    if ((discount+paymentAmount) > amountToPayIncludingPrincipal) {
        alert('Summation of Discount and Payment amount cannot be greater than the payment amount.');
        return false;
    }

    // Store the index for later use
    window.currentLoanIndex = index;

    // Show the confirmation popup
    showConfirmationPopup();
    return false; // Prevent form submission to allow confirmation
}

// Show the confirmation popup
function showConfirmationPopup() {
    document.getElementById('confirmationPopup').style.display = 'flex';
}

// Confirm payment and submit form
function confirm() {
    closeConfirmationPopup();
    const form = document.getElementById(`paymentForm_${window.currentLoanIndex}`);
    document.getElementById(`confirmInput_${window.currentLoanIndex}`).value = 'Confirm';
    form.submit(); // Submitting the form
}

// Close the confirmation popup
function closeConfirmationPopup() {
    document.getElementById('confirmationPopup').style.display = 'none';
}


document.addEventListener("DOMContentLoaded", function () {
    // Loop through each form by class name
    const forms = document.querySelectorAll('.paymentForm'); // Updated class name

    forms.forEach(function(form) {
        // Adjust this to the actual parent element or structure
        const amountToPayElement = document.querySelector('.full-amount-to-pay');
        if (amountToPayElement) {
            // Extract the numeric value from the text
            const amountToPay = parseFloat(amountToPayElement.textContent.replace(/[^0-9.-]+/g, ''));

            // Hide the form if the amount to pay is less than or equal to 0
            if (amountToPay <= 0) {
                form.style.display = 'none';
            }
        } else {
            console.error('No .full-amount-to-pay element found.');
        }
    });
});



function displayCustomerFileName(input) {
    const fileNameSpan = document.getElementById('file-name'); // Targeting the correct span by ID
    if (input.files && input.files[0]) {
        fileNameSpan.textContent = input.files[0].name; // Display the selected file name
    } else {
        fileNameSpan.textContent = 'No file chosen';
    }
}


function displayFileName(input) {
    const fileNameSpan = document.getElementById('file-name-' + input.id.split('_')[1]);
    if (input.files && input.files[0]) {
        fileNameSpan.textContent = input.files[0].name;
    } else {
        fileNameSpan.textContent = 'No file chosen';
    }
}

function uploadLoanFile(index) {
    const form = document.getElementById(`uploadForm_${index}`);
    const customer_id = document.getElementById('customer_id').value; // Get the value of customer_id
    const loan_id = document.getElementById(`loan_id_${index}`).value; // Get the value of customer_id
    const customer_name = document.getElementById('customer_name').value; // Get the value of customer_id
    const formData = new FormData(form);
    const fileInput = form.querySelector('input[type="file"]');
    const file = fileInput.files[0]; // Get the selected file

    if (file.size > 150 * 1024) { // Check if file size is greater than 150KB (150 * 1024 bytes)
        document.getElementById(`upload-status-${index}`).textContent = 'File size exceeds 150KB';
        document.getElementById(`upload-status-${index}`).style.color = 'red';
        return; // Prevent the file from being uploaded
    }

    const parts = customer_name.split(' ');

    // Extract the first name and last name
    const firstName = parts[1]; // Assuming the first name is the second part
    const lastName = parts[parts.length - 1]; // Assuming the last name is the last part

    // Create a new string with first name and last name
    const customer_name_revised = `${firstName} ${lastName}`;

    // Add the customer_id to the FormData object
    formData.append('customer_id', customer_id);
    formData.append('customer_name', customer_name_revised);
    formData.append('loan_id', loan_id);

    // Prevent default form submission
    event.preventDefault();

    fetch('/upload', {
        method: 'POST',
        body: formData
    })
    .then(response => {
        if (response.ok) {
            document.getElementById(`upload-status-${index}`).textContent = 'File uploaded successfully';
            document.getElementById(`upload-status-${index}`).style.color = 'green';
        } else {
            return response.text().then(text => {
                document.getElementById(`upload-status-${index}`).textContent = text;
                document.getElementById(`upload-status-${index}`).style.color = 'red';
            });
        }
    })
    .catch(error => {
        document.getElementById(`upload-status-${index}`).textContent = 'Error uploading file';
        document.getElementById(`upload-status-${index}`).style.color = 'red';
    });
}

function uploadFile() {
    const form = document.getElementById('uploadForm');
    const customer_id = document.getElementById('customer_id').value; // Get the value of customer_id
    const customer_name = document.getElementById('customer_name').value; // Get the value of customer_id
    const formData = new FormData(form);
    const fileInput = form.querySelector('input[type="file"]'); // Get the file input element
    const file = fileInput.files[0]; // Get the selected file

    // Check if the file size exceeds 150KB
    if (file.size > 150 * 1024) {
        document.getElementById(`upload-status`).textContent = 'File size exceeds 150KB';
        document.getElementById(`upload-status`).style.color = 'red';
        return; // Prevent the file from being uploaded
    }

    const parts = customer_name.split(' ');

    // Extract the first name and last name
    const firstName = parts[1]; // Assuming the first name is the second part
    const lastName = parts[parts.length - 1]; // Assuming the last name is the last part

    // Create a new string with first name and last name
    const customer_name_revised = `${firstName} ${lastName}`;

    // Add the customer_id to the FormData object
    formData.append('customer_id', customer_id);
    formData.append('customer_name', customer_name_revised);

    // Prevent default form submission
    event.preventDefault();

    fetch('/uploadCustDocs', {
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

document.addEventListener("DOMContentLoaded", function() {
    const buttons = document.querySelectorAll('.view-loan-doc');
    buttons.forEach(button => {
        button.addEventListener('click', function() {
            const documentSection = this.nextElementSibling;
            if (!documentSection || !documentSection.classList.contains('document-section')) {
                console.error('Document section not found');
                return;
            }

            const fileList = documentSection.querySelector('.file-list');
            const loan_id = this.id.split('_')[1]; // Extract loan ID from button ID
            const customer_id = document.getElementById('customer_id').value; // Get customer ID
            const customer_name = document.getElementById('customer_name').value; // Get customer name

            // Clean up customer name by extracting the first and last name
            const parts = customer_name.split(' ');
            const firstName = parts[1] || '';
            const lastName = parts[parts.length - 1] || '';
            const customer_name_revised = `${firstName} ${lastName}`.trim();

            // Toggle visibility and fetch documents
            if (documentSection.style.display === 'none' || !documentSection.style.display) {
                fetchDocuments(customer_id, customer_name_revised, loan_id, fileList, documentSection);
            } else {
                documentSection.style.display = 'none';
            }
        });
    });

    function fetchDocuments(customer_id, customer_name, loan_id, fileList, documentSection) {
    fetch(`/list_documents?customer_id=${customer_id}&customer_name=${customer_name}&loan_id=${loan_id}`)
        .then(response => response.json())
        .then(files => {
            fileList.innerHTML = ''; // Clear existing list

            if (files.length === 0) {
                fileList.innerHTML = '<li>No documents available.</li>';
            } else {
                files.forEach(file => {
                    const li = document.createElement('li');
                    const a = document.createElement('a');
                    a.href = file.url; // Use the public URL from the backend
                    a.textContent = file.name;  // Display only the file name
                    a.target = '_blank'; // Open in new tab
                    li.appendChild(a);
                    fileList.appendChild(li);
                });
            }
            documentSection.style.display = 'block';
        })
        .catch(error => {
            console.error('Error fetching documents:', error);
        });
}
        // Hide document section if clicked outside
    document.addEventListener('click', function(event) {
        buttons.forEach(button => {
            const documentSection = button.nextElementSibling;
            if (documentSection && documentSection.classList.contains('document-section')) {
                // Check if click is outside of documentSection
                if (!documentSection.contains(event.target) && !button.contains(event.target)) {
                    documentSection.style.display = 'none';
                }
            }
        });
    });
});

document.addEventListener("DOMContentLoaded", function() {
    const button = document.querySelector('.view-customer-doc'); // Only one button
    const documentSection = document.querySelector('.document-section');
    const fileList = document.querySelector('.file-list');
    const noAttachmentsMessage = document.createElement('p');
    noAttachmentsMessage.textContent = 'No attachments available';
    noAttachmentsMessage.style.display = 'none';
    noAttachmentsMessage.style.color = 'black'; // This changes the text color to black
    documentSection.insertBefore(noAttachmentsMessage, fileList); // Insert message before file list

    button.addEventListener('click', function(event) {
        event.stopPropagation(); // Prevent the click event from bubbling up to the document

        if (!documentSection || !documentSection.classList.contains('document-section')) {
            console.error('Document section not found');
            return;
        }

        const customer_id = document.getElementById('customer_id').value; // Get customer ID
        const customer_name = document.getElementById('customer_name').value; // Get customer name

        // Clean up customer name by extracting the first and last name
        const parts = customer_name.split(' ');
        const firstName = parts[1] || '';
        const lastName = parts[parts.length - 1] || '';
        const customer_name_revised = `${firstName} ${lastName}`.trim();

        // Toggle visibility and fetch documents
        if (documentSection.style.display === 'none' || !documentSection.style.display) {
            fetchDocuments(customer_id, customer_name_revised, fileList, documentSection, noAttachmentsMessage);
        } else {
            documentSection.style.display = 'none';
        }
    });

    function fetchDocuments(customer_id, customer_name, fileList, documentSection, noAttachmentsMessage) {
    fetch(`/list_customer_documents?customer_id=${customer_id}&customer_name=${customer_name}`)
        .then(response => response.json())
        .then(files => {
            fileList.innerHTML = ''; // Clear existing list

            if (files.length === 0) {
                noAttachmentsMessage.style.display = 'block'; // Show message if no files
                noAttachmentsMessage.style.fontSize = '10px'; // Set small font size
                noAttachmentsMessage.style.marginTop = '3px'; // Adjust this value to move it further down
                noAttachmentsMessage.style.alignItems = 'center'; // Center vertically
                noAttachmentsMessage.style.paddingTop = '5px'; // Add padding at the top
            } else {
                noAttachmentsMessage.style.display = 'none'; // Hide message if files exist
                files.forEach(file => {
                    const li = document.createElement('li');
                    const a = document.createElement('a');
                    a.href = file.url; // Use the public URL from the backend
                    a.textContent = file.name; // Display only the file name
                    a.target = '_blank';
                    li.appendChild(a);
                    fileList.appendChild(li);
                });
            }
            documentSection.style.display = 'block';
        })
        .catch(error => {
            console.error('Error fetching documents:', error);
        });
    }


    // Hide document section if clicked outside
    document.addEventListener('click', function(event) {
        if (!documentSection.contains(event.target) && !button.contains(event.target)) {
            documentSection.style.display = 'none';
        }
    });
});
