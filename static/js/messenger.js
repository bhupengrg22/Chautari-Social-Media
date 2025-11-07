
let socket = null;
const currentUserId = window.currentUserId;
window.currentUserName = "{{ request.user.profile.full_name|escapejs }}";
let isLoadingOlderMessages = false;
const ringtone = new Audio("/static/audio/ringtone.mp3");  // Add .mp3 in static folder
ringtone.loop = true;

// WebSocket + Typing + Message Logic
function initWebSocket(roomId) {
    if (socket) socket.close();

    socket = new WebSocket(`ws://${window.location.host}/ws/chat/${roomId}/`);

    socket.onopen = () => {
        console.log("✅ WebSocket connected");
        const input = document.querySelector("#message-input");
        const sendBtn = document.querySelector("#send-btn");

        const sendMessage = () => {
            const msg = input?.value?.trim();
            if (msg && socket.readyState === WebSocket.OPEN) {
                socket.send(JSON.stringify({ message: msg }));
                input.value = "";
            }
        };

        input?.addEventListener("keydown", (e) => {
            if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                sendMessage();
            }
        });

        sendBtn?.addEventListener("click", sendMessage);

        input?.addEventListener("input", () => {
            if (socket.readyState === WebSocket.OPEN) {
                socket.send(JSON.stringify({ typing: true }));
            }
        });
    };

    socket.onmessage = async (e) => {
        const data = JSON.parse(e.data);
        const chatBox = document.getElementById("chat-box");
        // ✅ Handle call logs (missed, answered, declined, canceled)
        if (data.message_type === "call_log") {
            const msgEl = document.createElement("div");
            msgEl.classList.add("message", "call-log", data.user_id === currentUserId ? "sent" : "received");

            let logText = "";

            switch (data.call_status) {
                case "missed":
                    logText = `<span style="color:red;">Missed call</span>`;
                    break;
                case "answered":
                    logText = `Call ended – ${formatDuration(data.call_duration)}`;
                    break;
                case "declined":
                    logText = `Call declined`;
                    break;
                case "cancelled":
                    logText = `Call canceled before pickup`;
                    break;
                default:
                    logText = data.message || "Call";
            }

            msgEl.innerHTML = `
        <div class="message-content">
            <div class="call-log">
                <i class="fas fa-phone-alt"></i>
                ${logText}
            </div>
            <div class="message-time">${new Date(data.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</div>
        </div>
    `;

            chatBox.appendChild(msgEl);
            scrollToBottomWhenReady();
            return; // prevent falling into the normal message handler
        }


        // ✅ New message received
        if (data.message) {
            const isSender = String(data.user_id) === String(currentUserId);
            const msgEl = document.createElement("div");
            msgEl.classList.add("message", isSender ? "sent" : "received");
            msgEl.dataset.msgId = data.message_id;

            const msgContent = document.createElement("div");
            msgContent.classList.add("message-content");
            msgContent.innerHTML = `
                ${data.message}
                <div class="message-time">
                  ${new Date(data.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                  ${isSender ? `<span class="message-status"><i class="fas fa-check"></i></span>` : ""}
                </div>
            `;

            msgEl.appendChild(msgContent);
            chatBox.appendChild(msgEl);
            scrollToBottomWhenReady();

            // ✅ Move chat item to top in sidebar
            const chatList = document.getElementById("chat-list");
            const chatItem = document.querySelector(`.chat-item[data-room-id="${data.room_id}"]`);

            if (chatItem && chatList) {
                chatList.removeChild(chatItem);
                chatList.insertBefore(chatItem, chatList.firstChild);

                // Add visual highlight
                chatItem.classList.add("highlight");
                setTimeout(() => chatItem.classList.remove("highlight"), 1500);

                // Update preview and timestamp
                const preview = chatItem.querySelector(".chat-preview");
                if (preview) preview.textContent = data.message;

                const time = chatItem.querySelector(".chat-time");
                if (time) time.textContent = "Just now";
            }
        }


        if (data.media_url && String(data.user_id) !== String(currentUserId)) {

            const isSender = true;
            const msgEl = document.createElement("div");
            msgEl.classList.add("message", "sent");

            let mediaHTML = '';
            if (data.media_type === "video") {
                mediaHTML = `<video controls width="250"><source src="${data.media_url}" type="video/mp4"></video>`;
            } else {
                mediaHTML = `<img src="${data.media_url}" class="chat-image" />`;
            }

            msgEl.innerHTML = `
        <div class="message-content">
            ${mediaHTML}
            <div class="message-time">
                ${new Date(data.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                <span class="message-status"><i class="fas fa-check"></i></span>
            </div>
        </div>
    `;

            const chatBox = document.getElementById("chat-box");
            chatBox.appendChild(msgEl);
            scrollToBottomWhenReady();
        }



        // ✅ Read receipt
        if (data.read_by && String(data.read_by) !== String(currentUserId)) {
            const sentUnseen = document.querySelectorAll(".message.sent:not(.read) .message-status i");

            sentUnseen.forEach((icon) => {
                icon.classList.remove("fa-check");
                icon.classList.add("fa-check-double", "read");
                icon.closest(".message").classList.add("read");
            });
        }

        // ✅ Typing indicator
        if (data.typing && String(data.user_id) !== String(currentUserId)) {
            const indicator = document.getElementById("typing-indicator");
            indicator.innerText = `${data.user} is typing...`;
            setTimeout(() => (indicator.innerText = ""), 2000);
        }
    };


    socket.onerror = (e) => console.error("WebSocket error:", e);
    socket.onclose = () => console.warn("WebSocket closed");
}

function setupScrollListener(roomId) {
    const chatBox = document.getElementById("chat-box");

    if (!chatBox) return console.warn("❌ chatBox not found");

    console.log("✅ Scroll listener attached");

    chatBox.addEventListener("scroll", async function () {
        if (chatBox.scrollTop < 100 && !isLoadingOlderMessages) {
            isLoadingOlderMessages = true;

            const firstMsg = chatBox.querySelector(".message");
            if (!firstMsg) return;

            const beforeId = firstMsg.dataset.msgId;

            document.getElementById("scroll-loader").style.display = "flex";

            try {
                const res = await fetch(`/chat/load_older/?room_id=${roomId}&before_id=${beforeId}`);
                const data = await res.json();

                if (data.html) {
                    const tempDiv = document.createElement("div");
                    tempDiv.innerHTML = data.html;
                    const oldHeight = chatBox.scrollHeight;

                    chatBox.prepend(...tempDiv.children);
                    const newHeight = chatBox.scrollHeight;
                    chatBox.scrollTop = newHeight - oldHeight;
                }
            } catch (err) {
                console.error("Failed to load older messages:", err);
            }

            document.getElementById("scroll-loader").style.display = "none";
            isLoadingOlderMessages = false;
        }
    });
}


// Handle Chat Item Click
document.querySelectorAll(".chat-item").forEach(item => {
    item.addEventListener("click", function () {
        const roomId = this.dataset.roomId;
        window.currentRoomId = roomId;

        // Remove 'active' from all chat items
        document.querySelectorAll(".chat-item").forEach(el => el.classList.remove("active"));

        // Add 'active' to the clicked one
        this.classList.add("active");

        // Hide sidebar on small screens
        if (window.innerWidth <= 768) {
            document.querySelector(".messenger-sidebar")?.classList.add("hidden");
        }

        fetch(`/chat/room/${roomId}/`)
            .then(res => res.text())
            .then(html => {
                const chatWindow = document.getElementById("chat-window");
                chatWindow.innerHTML = html;

                // Delay everything until the DOM is painted and rendered
                requestAnimationFrame(() => {
                    // Allow layout to stabilize
                    setTimeout(() => {
                        initWebSocket(roomId);
                        setupScrollListener(roomId);
                        initRoomPartialScripts(roomId);

                        // Use a reliable scrollToBottom after full paint
                        scrollToBottomWhenReady();

                        // ✅ Mark as read
                        const badge = document.getElementById(`badge-${roomId}`);
                        if (badge) badge.style.display = "none";

                        if (socket?.readyState === WebSocket.OPEN) {
                            socket.send(JSON.stringify({ mark_read: true }));
                        } else {
                            setTimeout(() => {
                                if (socket?.readyState === WebSocket.OPEN) {
                                    socket.send(JSON.stringify({ mark_read: true }));
                                }
                            }, 300);
                        }
                    }, 50);
                });
            });

    });
});


// Back Button for Mobile
document.addEventListener("click", function (e) {
    if (e.target.closest(".back-button")) {
        document.querySelector(".messenger-sidebar")?.classList.remove("hidden");
        document.getElementById("chat-window").innerHTML = `
    <div class="empty-chat-state">
      <div class="empty-icon"><i class="fas fa-comments"></i></div>
      <h3>Select a conversation</h3>
      <p>Choose an existing chat or start a new one</p>
    </div>
  `;
    }
});

// Auto-load chat if room_id exists in URL
const autoRoom = document.querySelector('.chat-item');
if (autoRoom) {
    autoRoom.click();
}



document.addEventListener('DOMContentLoaded', function () {
    const modal = document.getElementById('group-chat-modal');
    const openButtons = document.querySelectorAll('[data-target="group-chat-modal"]');
    const closeButton = document.getElementById('group-chat-close-btn');
    const cancelButton = document.getElementById('gc-cancel-btn');
    const searchInput = document.getElementById('gc-user-search');
    const userSelect = document.getElementById('gc-user-select');
    const selectedUsersContainer = document.getElementById('gc-selected-users');

    // Open modal when trigger buttons are clicked
    openButtons.forEach(button => {
        button.addEventListener('click', () => {
            modal.style.display = 'flex';
        });
    });


    // Close modal when close button or cancel button is clicked
    [closeButton, cancelButton].forEach(button => {
        button.addEventListener('click', () => {
            modal.style.display = 'none';
        });
    });

    // Close modal when clicking outside the modal content
    modal.addEventListener('click', (e) => {
        if (e.target === modal) {
            modal.style.display = 'none';
        }
    });
    // Search functionality for user list
    searchInput.addEventListener('input', function () {
        const searchTerm = this.value.toLowerCase();
        const userOptions = document.querySelectorAll('#gc-user-list .user-option');

        userOptions.forEach(option => {
            const fullName = option.getAttribute('data-name');
            if (fullName.includes(searchTerm)) {
                option.style.display = 'block';
            } else {
                option.style.display = 'none';
            }
        });
    });



    // Update selected users display when selection changes
    document.querySelectorAll('#gc-user-list input[type="checkbox"]').forEach(cb => {
        cb.addEventListener('change', function () {
            selectedUsersContainer.innerHTML = ''; // reset
            document.querySelectorAll('#gc-user-list input[type="checkbox"]:checked').forEach(checked => {
                const tag = document.createElement('div');
                tag.className = 'selected-user-tag';
                tag.innerHTML = `
        ${checked.parentElement.textContent.trim()}
        <button class="remove-user-btn" data-user-id="${checked.value}">&times;</button>
      `;
                selectedUsersContainer.appendChild(tag);
            });
        });
    });


    // Remove user when remove button is clicked
    selectedUsersContainer.addEventListener('click', function (e) {
        if (e.target.classList.contains('remove-user-btn')) {
            const userId = e.target.getAttribute('data-user-id');
            const checkbox = document.querySelector(`#gc-user-list input[value="${userId}"]`);
            if (checkbox) {
                checkbox.checked = false;
                checkbox.dispatchEvent(new Event('change'));
            }
        }
    });

});
function scrollToBottomWhenReady(maxRetries = 10) {
    const chatBox = document.getElementById("chat-box");

    if (!chatBox) return;

    // Wait until messages are painted
    const checkScroll = () => {
        const contentHeight = chatBox.scrollHeight;
        const visibleHeight = chatBox.clientHeight;

        if (contentHeight > visibleHeight || maxRetries <= 0) {
            chatBox.scrollTop = contentHeight;
            console.log("✅ Instant scroll to bottom after layout");
        } else {
            console.log(`⏳ Waiting for render... ${10 - maxRetries + 1}`);
            setTimeout(() => scrollToBottomWhenReady(maxRetries - 1), 100);
        }
    };

    checkScroll();
}
function initRoomPartialScripts(roomId) {
    // ✅ Init dropdowns
    const chatMenuBtn = document.getElementById('chat-menu-btn');
    const chatOptionsDropdown = document.getElementById('chat-options-dropdown');

    if (chatMenuBtn && chatOptionsDropdown) {
        chatMenuBtn.addEventListener('click', function (e) {
            e.stopPropagation();
            chatOptionsDropdown.classList.toggle('show');
        });

        document.addEventListener('click', function () {
            chatOptionsDropdown.classList.remove('show');
        });

        chatOptionsDropdown.addEventListener('click', function (e) {
            e.stopPropagation();
        });
    }

    // ✅ Init modals
    const confirmationModal = document.getElementById('confirmation-modal');
    const modalTitle = document.getElementById('modal-title');
    const modalMessage = document.getElementById('modal-message');
    const modalCancelBtn = document.getElementById('modal-cancel-btn');
    const modalConfirmBtn = document.getElementById('modal-confirm-btn');

    const groupNameModal = document.getElementById('group-name-modal');
    const groupNameCancelBtn = document.getElementById('group-name-cancel-btn');
    const groupNameSaveBtn = document.getElementById('group-name-save-btn');

    const viewProfileBtn = document.getElementById('view-profile-btn');
    const membersListBtn = document.getElementById('members-list-btn');
    const changeGroupNameBtn = document.getElementById('change-group-name-btn');
    const changeGroupAvatarBtn = document.getElementById('change-group-avatar-btn');
    const leaveGroupBtn = document.getElementById('leave-group-btn');
    const deleteChatBtn = document.getElementById('delete-chat-btn');

    let currentAction = null;

    function openConfirmation(title, message, action) {
        currentAction = action;
        modalTitle.textContent = title;
        modalMessage.textContent = message;
        confirmationModal.classList.add('show');
        chatOptionsDropdown?.classList.remove('show');
    }

    function closeAllModals() {
        confirmationModal?.classList.remove('show');
        groupNameModal?.classList.remove('show');
    }

    viewProfileBtn?.addEventListener('click', function () {
        // Implement view profile
    });

    membersListBtn?.addEventListener('click', function () {
        alert('Show members list');
        chatOptionsDropdown?.classList.remove('show');
    });

    changeGroupNameBtn?.addEventListener('click', function () {
        groupNameModal?.classList.add('show');
        chatOptionsDropdown?.classList.remove('show');
    });

    changeGroupAvatarBtn?.addEventListener('click', function () {
        alert('Change group avatar');
        chatOptionsDropdown?.classList.remove('show');
    });

    leaveGroupBtn?.addEventListener('click', function () {
        openConfirmation('Leave Group', 'Are you sure you want to leave this group?', 'leave_group');
    });

    deleteChatBtn?.addEventListener('click', function () {
        openConfirmation('Delete Chat', 'Are you sure you want to delete this chat?', 'delete_chat');
    });

    modalCancelBtn?.addEventListener('click', closeAllModals);
    groupNameCancelBtn?.addEventListener('click', closeAllModals);

    modalConfirmBtn?.addEventListener('click', function () {
        closeAllModals();
        if (currentAction === 'leave_group') {
            alert('Leave group logic here');
        } else if (currentAction === 'delete_chat') {
            alert('Delete chat logic here');
        }
    });

    groupNameSaveBtn?.addEventListener('click', function () {
        const newName = document.getElementById('new-group-name')?.value.trim();
        if (newName) {
            alert('New group name: ' + newName);
            closeAllModals();
        } else {
            alert('Please enter a valid name');
        }
    });

    confirmationModal?.addEventListener('click', function (e) {
        if (e.target === confirmationModal) {
            closeAllModals();
        }
    });

    groupNameModal?.addEventListener('click', function (e) {
        if (e.target === groupNameModal) {
            closeAllModals();
        }
    });



    const voiceBtn = document.getElementById("voice-call-btn");
    if (voiceBtn) {
        voiceBtn.addEventListener("click", () => {
            if (roomId) {
                // ✅ Use notifSocket, not socket
                if (window.notifSocket?.readyState === WebSocket.OPEN) {
                    window.notifSocket.send(JSON.stringify({
                        incoming_call: true,
                        room_id: roomId,
                        caller: window.currentUserName || "Caller"
                    }));
                }

                // ✅ Open call UI
                window.open(`/chat/call/${roomId}/?caller=1`, "_blank");

                console.log('📞 Call button clicked via notifSocket');
            } else {
                alert("Room not loaded yet.");
            }
        });
    }
    // ✅ Media Upload Handler
    const mediaInput = document.getElementById('media-input');
    if (mediaInput) {
        mediaInput.addEventListener('change', function () {
            const formData = new FormData();
            formData.append('media', this.files[0]);
            formData.append('room_id', roomId);  // use the passed roomId, not window

            fetch('/chat/upload_media/', {
                method: 'POST',
                body: formData,
                headers: {
                    'X-CSRFToken': getCSRF()
                }
            })
                .then(res => res.json())
                .then(data => {
                    if (data.success) {
                        const chatBox = document.getElementById("chat-box");
                        const msgEl = document.createElement("div");
                        msgEl.classList.add("message", "sent");  // sender message

                        const timestamp = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

                        let mediaHTML = '';
                        if (data.media_type === "video") {
                            mediaHTML = `<video controls width="250"><source src="${data.media_url}" type="video/mp4"></video>`;
                        } else {
                            mediaHTML = `<img src="${data.media_url}" class="chat-image" />`;
                        }

                        msgEl.innerHTML = `
      <div class="message-content">
        ${mediaHTML}
        <div class="message-time">${timestamp}<span class="message-status"><i class="fas fa-check"></i></span></div>
      </div>
    `;

                        chatBox.appendChild(msgEl);
                        scrollToBottomWhenReady();
                    } else {
                        alert("Upload failed: " + (data.error || "Unknown error"));
                    }
                });

        });
    }
    document.addEventListener('click', function (e) {
        const media = e.target.closest('.chat-media');
        if (media) {
            const mediaViewer = document.getElementById('media-viewer-modal');
            const fullImage = document.getElementById('full-size-image');
            const fullVideo = document.getElementById('full-size-video');

            if (media.dataset.type === 'image') {
                fullImage.src = media.dataset.src;
                fullImage.style.display = 'block';
                fullVideo.style.display = 'none';
            } else {
                fullVideo.src = media.dataset.src;
                fullVideo.style.display = 'block';
                fullImage.style.display = 'none';
            }

            mediaViewer.style.display = 'flex';
        }
    });
    document.addEventListener("click", function (e) {
        if (e.target.classList.contains("action-toggle")) {
            e.stopPropagation();
            const dropdown = e.target.nextElementSibling;
            const isShowing = dropdown.classList.contains('show');

            // Close all
            document.querySelectorAll(".dropdown-menu").forEach(menu => {
                menu.classList.remove("show");
            });

            // Show current
            if (!isShowing) dropdown.classList.add("show");
        }
    });

    // Close media viewer on clicking X button
    document.getElementById('close-media-viewer')?.addEventListener('click', () => {
        const mediaViewer = document.getElementById('media-viewer-modal');
        const fullVideo = document.getElementById('full-size-video');
        const fullImage = document.getElementById('full-size-image');

        mediaViewer.style.display = 'none';

        // Stop video playback if visible
        if (fullVideo && fullVideo.style.display === 'block') {
            fullVideo.pause();
            fullVideo.currentTime = 0;
        }

        // Clear sources
        if (fullImage) fullImage.src = "";
        if (fullVideo) fullVideo.src = "";
    });




    // ✅ Scroll to bottom on load
    scrollToBottomWhenReady();
}
function getCSRF() {
    const csrfInput = document.querySelector('[name=csrfmiddlewaretoken]');
    return csrfInput ? csrfInput.value : '';
}

document.addEventListener("click", function () {
    document.querySelectorAll(".dropdown-menu").forEach(menu => {
        menu.classList.remove("show");
    });
});
function replyMessage(msgId) {
    alert("Replying to message: " + msgId);
}

function deleteForMe(msgId) {
    fetch(`/chat/delete_for_me/${msgId}/`, {
        method: "POST",
        headers: {
            "X-CSRFToken": getCSRF()
        }
    }).then(() => location.reload());
}

function deleteForEveryone(msgId) {
    fetch(`/chat/delete_for_everyone/${msgId}/`, {
        method: "POST",
        headers: {
            "X-CSRFToken": getCSRF()
        }
    }).then(() => location.reload());
}

