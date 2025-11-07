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
    document.querySelectorAll('.view-post-like-btn').forEach(button => {
        button.addEventListener('click', function () {

            let postId = this.dataset.postId;
            let likeButton = this;

            console.log("postId:", postId);
            fetch(`/post/toggle-like/${postId}/`, {
                method: "POST",
                headers: {
                    "X-CSRFToken": getCookie('csrftoken'),
                    "Content-Type": "application/json"
                },
                credentials: "include"
            })
                .then(response => response.json())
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

    // Comment submission
    document.addEventListener("click", function (event) {
        if (event.target.closest('.view-post-submit-comment')) {

            let button = event.target.closest('.view-post-submit-comment');
            let postId = button.dataset.postId;
            let inputField = document.getElementById(`view-post-commentInput-${postId}`);

            if (!inputField) {
                console.error(`No input field found for Post ID: ${postId}`);
                return;
            }

            let commentText = inputField.value.trim();

            if (commentText === "") {
                console.warn("Empty comment, submission stopped.");
                return;
            }

            button.disabled = true;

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
                        let commentList = document.querySelector(`#view-post-comment-list-${postId}`);

                        let newComment = document.createElement("div");
                        newComment.classList.add("view-post-comment");
                        newComment.innerHTML = `
                        <img src="${data.profile_pic}" alt="Profile" class="view-post-comment-pic">
                        <div class="view-post-comment-body">
                            <h6 style="margin: 0;
        font-size: 0.9rem;
        font-weight: 600;
        margin-bottom: 0.2rem;">${data.user}</h6>
                            <p style=" margin: 0;
        font-size: 0.9rem;
        line-height: 1.4;">${data.content}</p>
                            <p style="font-size: 0.75rem;
        color: #888;
        margin-top: 2px;">${'just now'}</p>
                        </div>
                    `;
                        commentList.prepend(newComment);

                        let commentCountElement = document.querySelector(`.view-post-comment-count[data-post-id="${postId}"]`);
                        if (commentCountElement) {
                            commentCountElement.textContent = `${data.comment_count}`;
                        }

                        inputField.value = "";
                    }
                })
                .catch(error => console.error("Fetch error:", error))
                .finally(() => {
                    button.disabled = false;
                });
        }
    });

});

// show comment
document.addEventListener('DOMContentLoaded', function () {
    const moreButtons = document.querySelectorAll('.view-post-more-comments-btn');

    moreButtons.forEach(button => {
        button.addEventListener('click', function (event) {
            event.preventDefault();

            const targetId = button.getAttribute('data-target');
            const hiddenComments = document.getElementById(targetId);

            if (hiddenComments) {
                hiddenComments.style.display = 'block';
                // Hide the “View More Comments” button after clicked
                button.parentNode.style.display = 'none';
            }
        });
    });
});