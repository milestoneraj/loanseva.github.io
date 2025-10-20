document.addEventListener('DOMContentLoaded', function() {
    var walletLayer = document.getElementById('wallet-layer');
    var addMoneyBtn = document.getElementById('addMoneyBtn');
    var addMoneyContainer = document.getElementById('addMoneyContainer');

    function toggleWallet() {
        if (walletLayer.classList.contains('hidden')) {
            walletLayer.classList.remove('hidden');
            document.addEventListener('click', handleOutsideClick);
        } else {
            walletLayer.classList.add('hidden');
            document.removeEventListener('click', handleOutsideClick);
        }
    }

    function showAddMoneyInput() {
        addMoneyBtn.classList.add('hidden');
        addMoneyContainer.classList.remove('hidden');
    }

    function handleOutsideClick(event) {
        var isClickInsideWallet = walletLayer.contains(event.target);
        var isClickInsideAddMoney = addMoneyContainer.contains(event.target);
        var isClickInsideWalletIcon = document.querySelector('.wallet-icon').contains(event.target);

        if (!isClickInsideWallet && !isClickInsideAddMoney && !isClickInsideWalletIcon) {
            addMoneyContainer.classList.add('hidden');
            addMoneyBtn.classList.remove('hidden');
            walletLayer.classList.add('hidden');
            document.removeEventListener('click', handleOutsideClick);
        }
    }

    function submitMoney() {
        var amount = document.getElementById('moneyAmount').value;
        if (amount) {
            // AJAX call to send amount to the server
            fetch('/add_money', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ added_money: amount })
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    var walletBalance = document.getElementById('wallet-balance');
                    var addedMoney = document.getElementById('added_money');
                    walletBalance.textContent = data.new_balance.toFixed(2);
                    addedMoney.textContent = data.new_added_money.toFixed(2);
                    addMoneyContainer.classList.add('hidden');
                    addMoneyBtn.classList.remove('hidden');
                    document.getElementById('moneyAmount').value = '';
                } else {
                    alert('Failed to add money. Please try again.');
                }
            });
        } else {
            alert('Please enter an amount.');
        }
    }

    document.querySelector('.wallet-icon').addEventListener('click', toggleWallet);
    addMoneyBtn.addEventListener('click', showAddMoneyInput);
    document.getElementById('addMoneyContainer').querySelector('button').addEventListener('click', submitMoney);
});
