// Function to toggle the visibility of the notification dropdown
function toggleMenu() {
    document.querySelector('.dropdown-content').classList.toggle('show');
}

// Event listener for the inbox button
document.getElementById('inbox').addEventListener('click', function(event) {
    event.preventDefault();
    console.log('Inbox clicked');

    // Get notification list and clear previous notifications
    const notificationList = document.getElementById('notification-list');
    notificationList.innerHTML = ''; // Clear previous notifications
    console.log('Notification list cleared');

    // Fetch notifications from the server
    fetch('/notifications')
        .then(response => {
            console.log('Fetching notifications');
            return response.json();
        })
        .then(data => {
            console.log('Notifications fetched:', data);
            data.sort((a, b) => new Date(b.date) - new Date(a.date));
            // Check if there are any notifications
            if (data.length > 0) {
                data.forEach(notification => {
                    const li = document.createElement('li');
                    const nameParts = notification.customer_name.split(' ');
                    const customer_name_revised = `${nameParts[1]} ${nameParts[nameParts.length - 1]}`;
                    const hasReminder = 'reminder' in notification;

                    if (notification._id.startsWith('PMT')) {
                        li.textContent = `Payment successful. ${notification._id}:\n` +
                                         `₹${notification.payment_amount} made by ${customer_name_revised} on ${notification.payment_date}`;
                    } else if (notification._id.startsWith('LN') && hasReminder) {
                        li.textContent = `Payment ${notification.reminder}\n` +
                                         `${notification._id} by ${customer_name_revised} on ${notification.payment_due_date}`;
                    } else if (notification._id.startsWith('LN') && !hasReminder) {
                        li.textContent = `New Loan sanctioned. ${notification._id}: \n` +
                                         `₹${notification.borrowing_amount} by ${customer_name_revised} with ROI ${notification.interest_percentage}% p.m. on ${notification.borrowing_date}`;
                    } else if (notification._id.startsWith('CUST')) {
                        li.textContent = `New Customer registered.\n` +
                                         `${notification._id} named ${notification.customer_name} on ${notification.registration_date}`;
                    }
                    li.classList.add('notification-item'); // Add class for styling
                    notificationList.appendChild(li);
                });
            } else {
                notificationList.innerHTML = '<li class="no-notifications">No new notifications</li>';
            }

            // Display the notification layer
            const notificationLayer = document.getElementById('notification-layer');
            notificationLayer.style.display = 'block';
            notificationLayer.classList.add('active');
            console.log('Notification layer displayed');
        })
        .catch(error => console.error('Error fetching notifications:', error));
});

// Event listener to close notification layer when clicking outside
document.addEventListener('click', function(event) {
    const notificationLayer = document.getElementById('notification-layer');
    const inboxButton = document.getElementById('inbox');

    if (!notificationLayer.contains(event.target) && !inboxButton.contains(event.target)) {
        notificationLayer.classList.remove('active');
        setTimeout(() => {
            notificationLayer.style.display = 'none';
        }, 300); // Delay to allow transition
    }
});

// Event listener for notification list item clicks
document.getElementById('notification-list').addEventListener('click', function(event) {
    if (event.target.tagName === 'LI' && event.target.classList.contains('notification-item')) {
        event.stopPropagation();

        // Extract the ID from the notification item's text content
        const separators = /\b(LN|CUST|PMT|ADMN)\w*\b/;
        const match = event.target.textContent.match(separators);
        if (!match) {
            console.error('ID format not recognized');
            return;
        }
        const _id = match[0];

        // Fetch the notification details from the server
        fetch(`/notify-details/${_id}`)
            .then(response => {
                if (!response.ok) {
                    throw new Error('Network response was not ok');
                }
                return response.json();
            })
            .then(data => {
                const {
                    loan_id = '',
                    customer_name = '',
                    borrowing_amount = 0,
                    minimum_payment_due = 0,
                    payment_amount = 0,
                    total_amount_to_pay = 0,
                    payment_due_date = '',
                    payment_date = '',
                    amount_paid = 0,
                    discount = 0,
                    borrowing_date = '',
                    interest_percentage = 0,
                    phone = ''
                } = data;

                const currentDate = new Date();
                currentDate.setHours(0, 0, 0, 0);
                const dueDate = new Date(payment_due_date);
                const nameParts = customer_name.split(' ');
                const customer_name_revised = nameParts.length > 1 ? `${nameParts[1]} ${nameParts[nameParts.length - 1]}` : customer_name;
                let message = '';

                if (_id.startsWith('LN') && event.target.textContent.toUpperCase().includes('REMINDER')) {
                    let paymentMessage, aux_verb;
                    if (dueDate < currentDate) {
                        paymentMessage = 'Please ensure that your payment is completed by today, otherwise you may have to pay penalty charges.';
                        aux_verb = 'was';
                    } else {
                        paymentMessage = `Please ensure that the payment is completed by ${payment_due_date}. Thank you for your prompt attention to this matter.`;
                        aux_verb = 'is';
                    }
                    message = `PAYMENT REMINDER! (Loan ID: ${_id})\n\n` +
                              `Dear ${customer_name_revised},\n` +
                              `This is a reminder that the payment for your loan of ₹${borrowing_amount} ${aux_verb} due on ${payment_due_date}.\n` +
                              `Minimum Amount Due: ₹${minimum_payment_due}\n` +
                              `Total Amount Due: ₹${total_amount_to_pay}\n` +
                              paymentMessage;
                } else if (_id.startsWith('LN') && !event.target.textContent.toUpperCase().includes('REMINDER')) {
                    message = `Congratulations! \n\nDear ${customer_name_revised},\n` +
                              `We are pleased to inform you that your loan (Loan ID: ${_id}) of ₹${borrowing_amount} has been approved as of ${borrowing_date} with an interest rate of ${interest_percentage}% per month.\n` +
                              'Thank you for choosing our service. We look forward to assisting you further.';
                } else if (_id.startsWith('PMT')) {
                    let discount_msg = '';
                    if (discount > 0) {
                        discount_msg = `(Concession: ₹${discount}) `;
                    }
                    if(total_amount_to_pay > 0){
                        next_payment_msg =
                            'Your updated Loan details are as follows,\n' +
                            `Minimum Amount due: ₹${minimum_payment_due}\n` +
                            `Total Amount due: ₹${total_amount_to_pay}\n` +
                            `Payment Due Date: ${payment_due_date}.\n\n` +
                            'Thank you for your payment.';
                    }
                    else{
                        next_payment_msg =
                            `You have paid the full outstanding amount for Loan ID - ${loan_id}. `+
                            'Thank you for your timely payment.';
                    }
                    message = `Payment Successful! (Loan ID: ${loan_id}) \n\n` +
                              `Dear ${customer_name_revised},\n` +
                              `We are pleased to inform you that your payment of ₹${amount_paid} ` +
                              discount_msg +
                              `has been successfully processed on ${payment_date}. ` +
                              next_payment_msg;

                } else if (_id.startsWith('CUST')) {
                    message = `Dear ${customer_name_revised},\n` +
                              `Welcome to Loan Seva Group. Your registration is successfully completed. Please note your customer ID: ${_id}.\n` +
                              'Thank you for beginning your new journey with us.';
                } else {
                    message = 'Error! Something went wrong. Please check your details.' + _id;
                }

                const messageElement = document.getElementById('popup-message');
                messageElement.textContent = message;
                messageElement.style.whiteSpace = 'pre-wrap';

                const popup = document.getElementById('details-popup');
                popup.style.display = 'block';

                // Disable other parts of the page
                document.body.classList.add('disable-page');

                document.getElementById('copy-btn').addEventListener('click', function() {
                    copyToClipboard(message);
                });

                document.getElementById('copy-send-btn').addEventListener('click', function() {
                    copyToClipboard(message);
                    const sendConfirmation = confirm(`Do you want to send this message to ${phone}?`);
                    if (sendConfirmation) {
                        sendMessageToPhone(phone, message);
                    }
                });

                document.getElementById('close-popup').addEventListener('click', function() {
                    popup.style.display = 'none';
                    document.body.classList.remove('disable-page');
                });
            })
            .catch(error => console.error('Error fetching loan details:', error));
    }
});

function copyToClipboard(text) {
    navigator.clipboard.writeText(text).then(() => {
        document.getElementById('copy-status').textContent = 'Copied!';
        setTimeout(() => {
            document.getElementById('copy-status').textContent = '';
        }, 2000);
    });
}

function sendMessageToPhone(phoneNumber, message) {
    // Encode the message and phone number into a URL format
    const smsUrl = `sms:${phoneNumber}?&body=${encodeURIComponent(message)}`;

    // Open the SMS app with the pre-filled message
    window.location.href = smsUrl;
}



//// Event listener for the copy button
//document.getElementById('copy-btn').addEventListener('click', function(event) {
//    event.stopPropagation();
//    const popupMessage = document.getElementById('popup-message').textContent;
//    navigator.clipboard.writeText(popupMessage).then(() => {
//        const copyStatus = document.getElementById('copy-status');
//        copyStatus.textContent = 'Copied!';
//        copyStatus.style.display = 'block';
//
//        setTimeout(() => {
//            copyStatus.style.display = 'none';
//        }, 2000);
//    }).catch(error => console.error('Error copying text:', error));
//});

// Event listener to close the popup
document.getElementById('close-popup').addEventListener('click', function() {
    document.getElementById('details-popup').style.display = 'none';
    document.body.classList.remove('disable-page');
});

document.addEventListener('DOMContentLoaded', function () {
    const customerMenuBtn = document.getElementById('customerMenuBtn');
    const customerDropdown = document.getElementById('customerDropdown');
    const adminMenuBtn = document.getElementById('adminMenuBtn');
    const adminDropdown = document.getElementById('adminDropdown');

    let dropdownTimer;
    let currentOpenDropdown = null;

    function showDropdown(dropdown) {
        // Hide any currently open dropdown
        if (currentOpenDropdown && currentOpenDropdown !== dropdown) {
            hideDropdown(currentOpenDropdown);
        }
        dropdown.style.display = 'block';
        currentOpenDropdown = dropdown;

        // Clear any existing timer
        clearTimeout(dropdownTimer);

        // Set a new timer to hide the dropdown after 30 seconds
        dropdownTimer = setTimeout(function () {
            hideDropdown(dropdown);
        }, 10000); // 10 seconds
    }

    function hideDropdown(dropdown) {
        dropdown.style.display = 'none';
        currentOpenDropdown = null;
    }

    function handleMenuButtonClick(button, dropdown) {
        // Prevent page reload
        button.addEventListener('click', function (event) {
            event.preventDefault();
            if (dropdown.style.display === 'block') {
                hideDropdown(dropdown);
            } else {
                showDropdown(dropdown);
            }
        });

        // Handle hover for desktop
        button.addEventListener('mouseover', function () {
            showDropdown(dropdown);
        });

        button.addEventListener('mouseout', function () {
            hideDropdown(dropdown);
        });

        dropdown.addEventListener('mouseover', function () {
            showDropdown(dropdown);
        });

        dropdown.addEventListener('mouseout', function () {
            hideDropdown(dropdown);
        });

        // Handle touch events for mobile
        button.addEventListener('touchstart', function (event) {
            event.preventDefault();
            if (dropdown.style.display === 'block') {
                hideDropdown(dropdown);
            } else {
                showDropdown(dropdown);
            }
        });

        // Hide dropdown when clicking outside
        document.addEventListener('click', function (event) {
            if (!button.contains(event.target) && !dropdown.contains(event.target)) {
                hideDropdown(dropdown);
            }
        });
    }

    handleMenuButtonClick(customerMenuBtn, customerDropdown);
    handleMenuButtonClick(adminMenuBtn, adminDropdown);
});

document.addEventListener('DOMContentLoaded', function () {
    const searchInput = document.getElementById('searchInput');
    const searchResults = document.getElementById('searchResults');

    const links = [
        { text: "Register a New Customer", url: "/register" },
        { text: "View Registered Customers", url: "/list_customers" },
        { text: "View Admin Details", url: "/list_admins" },
        { text: "Payment Details", url: "/list_payments" },
        { text: "Ledger Entry", url: "/ledger_entries" }
    ];

    searchInput.addEventListener('input', function () {
        const query = searchInput.value.trim().toLowerCase();
        searchResults.innerHTML = '';

        if (query.length >= 3) {
            const matchingLinks = links.filter(link => link.text.toLowerCase().includes(query));

            if (matchingLinks.length > 0) {
                matchingLinks.forEach(link => {
                    const resultItem = document.createElement('a');
                    resultItem.href = link.url;
                    resultItem.classList.add('btn');
                    resultItem.textContent = link.text;
                    searchResults.appendChild(resultItem);
                });
            } else {
                const noResultItem = document.createElement('div');
                noResultItem.textContent = 'No matching results found';
                noResultItem.classList.add('no-results');
                searchResults.appendChild(noResultItem);
            }
        }
    });

    // Hide results when clicking outside
    document.addEventListener('click', function (event) {
        if (!searchInput.contains(event.target) && !searchResults.contains(event.target)) {
            searchResults.innerHTML = '';
        }
    });
});

// Event listener for the copy button
document.getElementById('copy-btn').addEventListener('click', function() {
    const copyButton = this;

    // Change button text to "Copied" and make it italic
    copyButton.textContent = 'Copied';
    copyButton.style.fontStyle = 'italic';

    // Copy the message to clipboard
    const message = document.getElementById('popup-message').textContent;
    navigator.clipboard.writeText(message)
        .then(() => {
            console.log('Message copied to clipboard.');
        })
        .catch(err => {
            console.error('Failed to copy message: ', err);
        });

    // After 20 seconds, revert the button text back to "Copy"
    setTimeout(() => {
        copyButton.textContent = 'Copy';
        copyButton.style.fontStyle = 'normal';
    }, 20000); // 20 seconds in milliseconds
});



