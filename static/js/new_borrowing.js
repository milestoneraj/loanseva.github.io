// Calculate loan details when input values change
function calculateLoanDetails() {
    const borrowingAmount = parseFloat(document.getElementById('borrowing_amount').value) || 0;
    const interestPercentage = parseFloat(document.getElementById('interest_percentage').value) || 0;
    const borrowingDate = new Date(document.getElementById('borrowing_date').value);

    const interestAmount = borrowingAmount * (interestPercentage / 100);
    const totalOutstanding = borrowingAmount + interestAmount;

    document.getElementById('minimum_payment_due').value = interestAmount.toFixed(2);
    document.getElementById('total_amount_to_pay').value = totalOutstanding.toFixed(2);

    const nextPaymentDueDate = new Date(borrowingDate);
    nextPaymentDueDate.setMonth(borrowingDate.getMonth() + 1);
    document.getElementById('payment_due_date').value = nextPaymentDueDate.toISOString().split('T')[0];
}

// Show the confirmation popup
function showConfirmationPopup() {
    document.getElementById('confirmationPopup').style.display = 'flex';
}

// Close the confirmation popup
function closeConfirmationPopup() {
    document.getElementById('confirmationPopup').style.display = 'none';
}

// Confirm loan and submit form
function confirmLoan() {
    closeConfirmationPopup();
    document.getElementById('confirmInput').value = 'Yes';
    document.getElementById('loanForm').submit();
}

// Validate form and show confirmation popup if valid
function validateForm() {
    const borrowingAmount = parseFloat(document.getElementById('borrowing_amount').value) || 0;
    const interestPercentage = parseFloat(document.getElementById('interest_percentage').value) || 0;
    const borrowingDate = document.getElementById('borrowing_date').value;

    if (borrowingAmount <= 0 || interestPercentage <= 0 || !borrowingDate) {
        alert('Please fill in all required fields with valid values.');
        return false;
    }

    // Show the confirmation popup
    showConfirmationPopup();
    return false; // Prevent form submission to allow confirmation
}

// Event listeners for form submission and confirmation buttons
document.getElementById('processLoanBtn').addEventListener('click', validateForm);
document.getElementById('yesBtn').addEventListener('click', confirmLoan);
document.getElementById('noBtn').addEventListener('click', closeConfirmationPopup);

// Event listeners for input changes to automatically update loan details
document.getElementById('borrowing_amount').addEventListener('input', calculateLoanDetails);
document.getElementById('interest_percentage').addEventListener('input', calculateLoanDetails);
document.getElementById('borrowing_date').addEventListener('input', calculateLoanDetails);
