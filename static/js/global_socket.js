document.addEventListener('DOMContentLoaded', function () {
    const userId = window.currentUserId;
    window.notifSocket = new WebSocket(`ws://${window.location.host}/ws/notifications/${userId}/`);

    window.notifSocket.onopen = () => console.log("✅ notifSocket connected in messenger.html");
    window.notifSocket.onerror = (e) => console.error("❌ notifSocket error", e);
    window.notifSocket.onclose = () => console.warn("⚠️ notifSocket closed");

    let ringtone = null;
    let callHandled = false;

    window.notifSocket.onmessage = function (e) {
        const data = JSON.parse(e.data);
        console.log("📥 [notifSocket] Received:", data);

        // 📞 Incoming call
        if (data.incoming_call) {
            if (callHandled) return;

            console.log("📞 Incoming call globally received", data);

            window.ringtone = window.ringtone || new Audio("/static/audio/ringtone.mp3");
            ringtone = window.ringtone;
            ringtone.loop = true;
            ringtone.play();

            const modal = document.getElementById("incoming-call-modal");
            const callerText = document.getElementById("caller-name-text");
            const acceptBtn = document.getElementById("accept-call-btn");
            const declineBtn = document.getElementById("decline-call-btn");

            if (callerText) callerText.innerText = `${data.caller} is calling...`;
            if (modal && acceptBtn && declineBtn) {
                modal.style.display = "flex";

                acceptBtn.onclick = () => {
                    if (callHandled) return;
                    callHandled = true;
                    ringtone.pause();
                    ringtone.currentTime = 0;
                    modal.style.display = "none";
                    window.open(`/chat/call/${data.room_id}/`, "_blank");
                };

                declineBtn.onclick = () => {
                    if (callHandled) return;
                    callHandled = true;
                    ringtone.pause();
                    ringtone.currentTime = 0;
                    modal.style.display = "none";

                    // Send decline back to caller
                    window.notifSocket.send(JSON.stringify({
                        call_declined: true,
                        room_id: data.room_id
                    }));
                };
            }
        }

        // 🚫 Caller left early (missed call)
        if (data.leave_call && data.caller_left_early === true) {
            console.log("✅ Caller canceled early — showing missed call modal");

            const incomingModal = document.getElementById("incoming-call-modal");
            const missedModal = document.getElementById("missed-call-modal");
            const callerName = data.user_name || "Unknown Caller";
            const callbackBtn = document.getElementById("callback-btn");

            if (incomingModal) incomingModal.style.display = "none";

            if (window.ringtone) {
                window.ringtone.pause();
                window.ringtone.currentTime = 0;
            }

            if (missedModal) {
                document.getElementById("missed-caller-name").textContent = `${callerName} ended the call before you answered.`;
                missedModal.style.display = "flex";
            }

            if (callbackBtn && data.room_id) {
                callbackBtn.onclick = () => {
                    missedModal.style.display = "none";
                    window.open(`/chat/call/${data.room_id}/?caller=1`, "_blank");
                };
            }

            // ✅ Save missed call to backend
            if (data.room_id && data.caller_id) {
                fetch('/chat/log_missed_call/', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': getCSRF()
                    },
                    body: JSON.stringify({
                        room_id: data.room_id,
                        caller_id: data.caller_id
                    })
                })
                    .then(res => res.json())
                    .then(response => {
                        if (response.success) {
                            console.log("✅ Missed call logged in chat:", response.message_id);
                        } else {
                            console.warn("❌ Failed to log missed call:", response.error);
                        }
                    });
            }

            callHandled = true;
        }
    };
});

// CSRF helper
function getCSRF() {
    const token = document.querySelector('[name=csrfmiddlewaretoken]');
    return token ? token.value : '';
}
