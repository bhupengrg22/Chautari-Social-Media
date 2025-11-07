window.userRooms = window.userRooms || [];

window.userRooms.forEach(roomId => {
  const socket = new WebSocket(`ws://${window.location.host}/ws/chat/${roomId}/`);

  socket.onmessage = function (e) {
    const data = JSON.parse(e.data);

    if (data.incoming_call && String(data.room_id) === String(roomId)) {
      // Play ringtone
      const ringtone = new Audio("/static/audio/ringtone.mp3");
      ringtone.loop = true;
      ringtone.play();

      // Show popup
      const modal = document.getElementById("incoming-call-modal");
      const callerText = document.getElementById("caller-name-text");
      callerText.textContent = `${data.caller} is calling...`;
      modal.style.display = "flex";

      // Accept
      document.getElementById("accept-call-btn").onclick = () => {
        ringtone.pause();
        ringtone.currentTime = 0;
        modal.style.display = "none";
        startVoiceCall(roomId);  // or redirect to chat if needed
      };

      // Decline
      document.getElementById("decline-call-btn").onclick = () => {
        ringtone.pause();
        ringtone.currentTime = 0;
        modal.style.display = "none";
      };
    }
  };
});

      // JavaScript to handle search dropdown
      // Search Field Functionality
      const searchForm = document.querySelector('.search-form');
      const searchInput = document.getElementById('searchInput');
      const searchButton = document.getElementById('searchButton');
      const searchDropdown = document.getElementById('searchDropdown');

      // Expand search field on focus
      searchInput.addEventListener('focus', () => {
          searchForm.classList.add('focused');
          searchDropdown.classList.add('show');
      });

      // Collapse search field on blur
      searchInput.addEventListener('blur', () => {
          if (!searchInput.value) {
              searchForm.classList.remove('focused');
          }
          setTimeout(() => {
              searchDropdown.classList.remove('show');
          }, 200);
      });

      // Show search icon when typing
      searchInput.addEventListener('input', () => {
          if (searchInput.value) {
              searchButton.classList.add('visible');
          } else {
              searchButton.classList.remove('visible');
          }
      });

      // Mark notifications as read
document.querySelectorAll('.notification-dropdown .dropdown-item').forEach(item => {
    item.addEventListener('click', () => {
        item.classList.add('read'); // Add a 'read' class
        item.style.opacity = '0.7'; // Dim the notification
    });
});

    let lastScrollTop = 0;
    const navbar = document.querySelector(".navbar");

    window.addEventListener("scroll", function () {
        let scrollTop = window.pageYOffset || document.documentElement.scrollTop;

        if (scrollTop > lastScrollTop) {
            // Scrolling down - hide navbar
            navbar.style.top = "-70px";
        } else {
            // Scrolling up - show navbar
            navbar.style.top = "0";
        }

        lastScrollTop = scrollTop;
    });

