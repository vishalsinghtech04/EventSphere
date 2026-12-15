// Interactive Multi-Step Event Creation Wizard

document.addEventListener('DOMContentLoaded', () => {
  let currentStep = 1;
  const totalSteps = 4;

  const btnNext = document.getElementById('btnNextStep');
  const btnPrev = document.getElementById('btnPrevStep');
  const btnSubmit = document.getElementById('btnSubmitEvent');

  const stepContainer1 = document.getElementById('wizardStep1');
  const stepContainer2 = document.getElementById('wizardStep2');
  const stepContainer3 = document.getElementById('wizardStep3');
  const stepContainer4 = document.getElementById('wizardStep4');

  function updateWizardUI() {
    // Hide all step sections
    [stepContainer1, stepContainer2, stepContainer3, stepContainer4].forEach((el, index) => {
      if (el) {
        el.style.display = (index + 1 === currentStep) ? 'block' : 'none';
      }
    });

    // Update step indicator tabs
    for (let i = 1; i <= totalSteps; i++) {
      const pill = document.getElementById(`stepPill${i}`);
      if (pill) {
        pill.classList.remove('active', 'completed');
        if (i === currentStep) pill.classList.add('active');
        else if (i < currentStep) pill.classList.add('completed');
      }
    }

    // Toggle navigation buttons
    if (btnPrev) btnPrev.style.display = (currentStep === 1) ? 'none' : 'inline-flex';
    if (btnNext) btnNext.style.display = (currentStep === totalSteps) ? 'none' : 'inline-flex';
    if (btnSubmit) btnSubmit.style.display = (currentStep === totalSteps) ? 'inline-flex' : 'none';

    // Trigger step specific actions
    if (currentStep === 2) {
      checkLiveVenueSuitability();
    } else if (currentStep === 4) {
      populateConfirmationSummary();
    }
  }

  if (btnNext) {
    btnNext.addEventListener('click', () => {
      if (validateCurrentStep(currentStep)) {
        if (currentStep < totalSteps) {
          currentStep++;
          updateWizardUI();
        }
      }
    });
  }

  if (btnPrev) {
    btnPrev.addEventListener('click', () => {
      if (currentStep > 1) {
        currentStep--;
        updateWizardUI();
      }
    });
  }

  function validateCurrentStep(step) {
    if (step === 1) {
      const name = document.getElementById('eventName').value.trim();
      const date = document.getElementById('eventDate').value;
      const startTime = document.getElementById('startTime').value;
      const endTime = document.getElementById('endTime').value;
      const participants = document.getElementById('expectedParticipants').value;
      const budget = document.getElementById('budget').value;

      if (!name) {
        alert('Please enter an event name.');
        return false;
      }
      if (!date || !startTime || !endTime) {
        alert('Please select event date, start time, and end time.');
        return false;
      }
      if (endTime <= startTime) {
        alert('End time must be after start time.');
        return false;
      }
      if (!participants || parseInt(participants) <= 0) {
        alert('Please enter a valid expected participant count.');
        return false;
      }
      if (budget !== '' && parseFloat(budget) < 0) {
        alert('Budget cannot be negative.');
        return false;
      }
      return true;
    }

    if (step === 2) {
      const selectedVenueId = document.getElementById('selectedVenueId').value;
      if (!selectedVenueId) {
        alert('Please select a venue before proceeding.');
        return false;
      }
      return true;
    }

    return true;
  }

  // Live venue suitability check via AJAX
  function checkLiveVenueSuitability() {
    const date = document.getElementById('eventDate').value;
    const startTime = document.getElementById('startTime').value;
    const endTime = document.getElementById('endTime').value;
    const participants = document.getElementById('expectedParticipants').value;
    const eventIdInput = document.getElementById('eventIdHidden');
    const eventId = eventIdInput ? eventIdInput.value : null;

    if (!date || !startTime || !endTime) return;

    fetch('/venues/check-suitability', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        event_date: date,
        start_time: startTime,
        end_time: endTime,
        expected_participants: participants,
        event_id: eventId
      })
    })
    .then(res => res.json())
    .then(data => {
      if (data.venues) {
        data.venues.forEach(item => {
          const card = document.getElementById(`venueCard_${item.id}`);
          const statusBadge = document.getElementById(`venueStatus_${item.id}`);
          const reasonText = document.getElementById(`venueReason_${item.id}`);
          const radioBtn = document.getElementById(`venueRadio_${item.id}`);
          const hiddenVenue = document.getElementById('selectedVenueId');

          if (card && statusBadge && reasonText) {
            if (item.suitable) {
              card.classList.remove('disabled');
              card.style.opacity = '1';
              statusBadge.className = 'badge badge-success';
              statusBadge.textContent = 'Available & Suitable';
              reasonText.textContent = `Capacity: ${item.capacity}`;
              if (radioBtn) radioBtn.disabled = false;

              if (hiddenVenue && hiddenVenue.value == item.id) {
                card.classList.add('selected');
                const selectedNameSpan = document.getElementById('selectedVenueNameDisplay');
                if (selectedNameSpan) selectedNameSpan.textContent = `${item.name} (Capacity: ${item.capacity})`;
              }
            } else {
              card.classList.add('disabled');
              card.style.opacity = '0.5';
              statusBadge.className = 'badge badge-danger';
              statusBadge.textContent = 'Unavailable';
              reasonText.textContent = item.reason;
              if (radioBtn) radioBtn.disabled = true;

              // Unselect if currently selected venue is unavailable
              if (hiddenVenue && hiddenVenue.value == item.id) {
                hiddenVenue.value = '';
                card.classList.remove('selected');
                const selectedNameSpan = document.getElementById('selectedVenueNameDisplay');
                if (selectedNameSpan) selectedNameSpan.textContent = 'None Selected';
              }
            }
          }
        });
      }
    })
    .catch(err => console.error('Suitability check failed:', err));
  }

  // Handle Venue Card clicks
  window.selectVenueCard = function(venueId, venueName, capacity) {
    const card = document.getElementById(`venueCard_${venueId}`);
    if (card && card.classList.contains('disabled')) {
      alert('This venue is unavailable or does not fit the event criteria.');
      return;
    }

    document.querySelectorAll('.venue-card').forEach(c => c.classList.remove('selected'));
    if (card) card.classList.add('selected');

    const hiddenVenue = document.getElementById('selectedVenueId');
    if (hiddenVenue) hiddenVenue.value = venueId;

    const selectedNameSpan = document.getElementById('selectedVenueNameDisplay');
    if (selectedNameSpan) selectedNameSpan.textContent = `${venueName} (Capacity: ${capacity})`;
  };

  // Quantity Stepper Controls
  window.adjustResourceQty = function(resId, delta, maxAvailable) {
    const input = document.getElementById(`resourceInput_${resId}`);
    if (input) {
      let currentVal = parseInt(input.value) || 0;
      let newVal = currentVal + delta;

      if (newVal < 0) newVal = 0;
      if (newVal > maxAvailable) {
        alert(`Only ${maxAvailable} unit(s) of this resource are available.`);
        newVal = maxAvailable;
      }

      input.value = newVal;
    }
  };

  // Populate final summary card
  function populateConfirmationSummary() {
    document.getElementById('sumName').textContent = document.getElementById('eventName').value;
    document.getElementById('sumType').textContent = document.getElementById('eventType').value;
    document.getElementById('sumDate').textContent = document.getElementById('eventDate').value;
    document.getElementById('sumTime').textContent = `${document.getElementById('startTime').value} - ${document.getElementById('endTime').value}`;
    document.getElementById('sumParticipants').textContent = document.getElementById('expectedParticipants').value;
    document.getElementById('sumBudget').textContent = `₹${parseFloat(document.getElementById('budget').value || 0).toLocaleString()}`;
    
    const venueNameSpan = document.getElementById('selectedVenueNameDisplay');
    document.getElementById('sumVenue').textContent = venueNameSpan ? venueNameSpan.textContent : 'None Selected';

    // Summary of selected resources
    const resSummaryList = document.getElementById('sumResourcesList');
    if (resSummaryList) {
      resSummaryList.innerHTML = '';
      let hasResources = false;

      document.querySelectorAll('.resource-qty-input').forEach(input => {
        const qty = parseInt(input.value) || 0;
        if (qty > 0) {
          hasResources = true;
          const resName = input.getAttribute('data-name');
          const li = document.createElement('li');
          li.textContent = `${resName}: ${qty} unit(s)`;
          resSummaryList.appendChild(li);
        }
      });

      if (!hasResources) {
        resSummaryList.innerHTML = '<li class="text-muted">No resources requested.</li>';
      }
    }
  }

  // Initial step setup
  updateWizardUI();
});
