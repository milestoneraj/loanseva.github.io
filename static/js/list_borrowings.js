function toggleLoans(customerId) {
  const loans = document.getElementById(customerId);
  if (loans.classList.contains('hidden')) {
    loans.classList.remove('hidden');
  } else {
    loans.classList.add('hidden');
  }
}

function toggleLoanDetails(loanId) {
  const details = document.getElementById(loanId);
  if (details.classList.contains('hidden')) {
    details.classList.remove('hidden');
  } else {
    details.classList.add('hidden');
  }
}
