    document.getElementById('sendOtpBtn').addEventListener('click', function() {
        const phone = document.getElementById('phone').value;  // Get phone number from input

        fetch('/send_otp', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded'
            },
            body: new URLSearchParams({phone: phone})  // Send the phone number to the server
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                alert('OTP sent to your phone!');
            } else {
                alert('Failed to send OTP: ' + data.error);
            }
        })
        .catch(error => {
            console.error('Error:', error);
            alert('An error occurred. Please try again.');
        });
    });

    document.getElementById('otp').addEventListener('input', function() {
        const otp = this.value;
        fetch('/verify_otp', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded'
            },
            body: `otp=${otp}`
        }).then(response => response.json())
          .then(data => {
              const signUpBtn = document.querySelector('button[type="submit"]');
              if (data.valid) {
                  signUpBtn.disabled = false;
              } else {
                  signUpBtn.disabled = true;
              }
          });
    });