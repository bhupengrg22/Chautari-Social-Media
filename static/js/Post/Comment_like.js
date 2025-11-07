console.log("hello");

document.addEventListener("DOMContentLoaded", function () {
    
    function getCookie(name) {
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            const cookies = document.cookie.split(';');
            for (let i = 0; i < cookies.length; i++) {
                const cookie = cookies[i].trim();
                if (cookie.startsWith(name + '=')) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }

    // Like button functionality
    document.querySelectorAll('.like-btn').forEach(button => {
        button.addEventListener('click', function () {
            
            let postId = this.dataset.postId;
            let likeButton = this;

            console.log("postId:", postId);
            fetch(`/post/toggle-like/${postId}/`, {
                method: "POST",
                headers: {
                    "X-CSRFToken": getCookie('csrftoken'), // Fetch CSRF dynamically
                    "Content-Type": "application/json"
                },
                credentials: "include"  // Ensures cookies are sent
            })
            .then(response => {
                if (!response.ok) {
                    throw new Error("Request failed with status " + response.status);
                }
                return response.json();
            })
            .then(data => {
                if (data.liked) {
                    likeButton.innerHTML = `<i class="fas fa-heart text-danger"></i> <span class="like-count">${data.like_count}</span>`;
                } else {
                    likeButton.innerHTML = `<i class="far fa-heart"></i> <span class="like-count">${data.like_count}</span>`;
                }
            })
            .catch(error => console.error("Error:", error));
        });
    });
// Comment form submission using event delegation
document.addEventListener("click", function (event) {
    if (event.target.closest('.submit-comment')) {
        let button = event.target.closest('.submit-comment');
        let postId = button.dataset.postId;
        let inputField = document.getElementById(`commentInput-${postId}`);

        if (!inputField) {
            console.error(`No input field found for Post ID: ${postId}`);
            return;
        }

        let commentText = inputField.value.trim();

        if (commentText === "") {
            console.warn("Empty comment, submission stopped.");
            return;
        }

        // Send comment to server
        fetch(`/post/add-comment/${postId}/`, {
            method: "POST",
            headers: {
                "X-CSRFToken": getCookie("csrftoken"),
                "Content-Type": "application/json"
            },
            credentials: "include",
            body: JSON.stringify({ content: commentText })
        })
        .then(response => response.json())
        .then(data => {
            if (data.status === "success") {
                // Redirect to full post view to show comment
                window.location.href = `/post/post/${postId}/`;
            } else {
                console.warn("Comment not saved:", data.message);
            }
        })
        .catch(error => console.error("Fetch error:", error));
    }
});

    
});
