document.addEventListener("DOMContentLoaded", function () {
    const badgeDesktop = document.querySelector('.notification-badge');
    const badgeMobile = document.querySelector('.notification-badge-sm');

    function updateBadges(count) {
        if (count > 0) {
            badgeDesktop.textContent = count;
            badgeDesktop.style.display = 'inline-block';

            if (badgeMobile) {
                badgeMobile.textContent = count;
                badgeMobile.style.display = 'inline-block';
            }
        } else {
            badgeDesktop.style.display = 'none';
            if (badgeMobile) {
                badgeMobile.style.display = 'none';
            }
        }
    }

    function fetchNotifications() {
        fetch('/post/notifications/')
            .then(response => response.json())
            .then(data => {
                let notificationDropdown = document.querySelector(".notification-list");
                let notificationList = "";

                if (data.notifications.length === 0) {
                    notificationList = `<li class="dropdown-item text-center text-muted">No new notifications</li>`;
                } else {
                    data.notifications.forEach(notification => {
                        let isUnread = notification.is_read ? "read" : "unread";
                        let notificationUrl = `/notifications/read/${notification.id}/`;

                        notificationList += `
                            <li class="dropdown-item ${isUnread}" data-id="${notification.id}" onclick="markNotificationAsRead('${notificationUrl}')">
                                <span class="notification-message">${notification.message}</span>
                                <span class="notification-time">${notification.created_at} ago </span>
                            </li>
                            <li><hr class="dropdown-divider"></li>
                        `;
                    });
                }

                notificationDropdown.innerHTML = notificationList;
                updateBadges(data.unread_count);
            })
            .catch(error => console.error("Error fetching notifications:", error));
    }

    window.markNotificationAsRead = function (notificationUrl) {
        window.location.href = notificationUrl;
    };

    setInterval(fetchNotifications, 10000);
    fetchNotifications();
});
