let currentImageIndex = null; // Track the currently selected image
let textOverlayCount = 0; // Track the number of text overlays
let editedImages = []; // Store edited images
let existingFiles = []; // Store existing files

// Handle File Upload and Preview
document.getElementById('mediaInput').addEventListener('change', function (event) {
    const mediaPreview = document.getElementById('mediaPreview');
    const files = event.target.files;

    // Append new files to existing files
    // Replace existingFiles with selected files (prevent duplication)
    const newFiles = Array.from(files);

    // Prevent adding duplicate files by checking filenames
    newFiles.forEach(file => {
        if (!existingFiles.some(existingFile => existingFile.name === file.name)) {
            existingFiles.push(file);
        }
    });

    // Update the file input with the combined files
    const dataTransfer = new DataTransfer();
    existingFiles.forEach(file => dataTransfer.items.add(file));
    document.getElementById('mediaInput').files = dataTransfer.files;

    // Clear previous previews
    mediaPreview.innerHTML = '';

    // Display all files
    existingFiles.forEach((file, i) => {
        const fileType = file.type.split('/')[0]; // 'image' or 'video'

        const reader = new FileReader();
        reader.onload = function (e) {
            const mediaElement = fileType === 'image'
                ? `<div class="media-item position-relative" data-index="${i}" onclick="openImageEditorModal(${i})">
                       <img src="${e.target.result}" class="img-fluid rounded" style="width: 100px; height: 100px; object-fit: cover;" alt="Uploaded Image">
                       ${i >= 4 && i === existingFiles.length - 1 ? `<div class="overlay">+${existingFiles.length - 4}</div>` : ''}
                   </div>`
                : `<video controls src="${e.target.result}" class="img-fluid rounded" style="width: 100px; height: 100px; object-fit: cover;" alt="Uploaded Video"></video>`;

            mediaPreview.insertAdjacentHTML('beforeend', mediaElement);
        };
        reader.readAsDataURL(file);
    });

    // Show "+X" overlay if more than 4 images are uploaded
    if (existingFiles.length > 4) {
        const overlay = document.createElement('div');
        overlay.className = 'overlay';
        overlay.textContent = `+${existingFiles.length - 4}`;
        overlay.style.position = 'absolute';
        overlay.style.top = '0';
        overlay.style.right = '0';
        overlay.style.background = 'rgba(0, 0, 0, 0.5)';
        overlay.style.color = 'white';
        overlay.style.padding = '5px';
        overlay.style.borderRadius = '5px';
        overlay.onclick = () => openImageEditorModal(4); // Open editor for the 5th image
        mediaPreview.lastElementChild.appendChild(overlay);
    }

    // Check post button state after file upload
    checkPostButtonState();
});

// Open Image Editor Modal
function openImageEditorModal(index) {
    currentImageIndex = index; // Track the selected image
    const file = existingFiles[index];

    const reader = new FileReader();
    reader.onload = function (e) {
        document.getElementById('editableImage').src = e.target.result;
    };
    reader.readAsDataURL(file);

    const imageEditorModal = new bootstrap.Modal(document.getElementById('imageEditorModal'));
    imageEditorModal.show();
}

// Apply Filters
function applyFilter(filter, value) {
    const image = document.getElementById('editableImage');
    image.style.filter = `${filter}(${value})`;
}

// Save Edited Image
function saveEditedImage() {
    const image = document.getElementById('editableImage');
    editedImages[currentImageIndex] = image.src; // Save the edited image
    alert('Changes saved!');
}

// Confirm Remove Image
function confirmRemoveImage() {
    showConfirmationModal('Are you sure you want to remove this image?', () => {
        removeCurrentImage();
        closeConfirmationModal(); // Close the confirmation modal after confirming
    });
}

// Remove Current Image
function removeCurrentImage() {
    existingFiles = existingFiles.filter((_, i) => i !== currentImageIndex);

    // Reset the file input to ensure duplicates don't appear
    const mediaInput = document.getElementById('mediaInput');
    mediaInput.value = ''; // Reset input to clear existing file references

    // Use DataTransfer to add the remaining files
    const dataTransfer = new DataTransfer();
    existingFiles.forEach(file => dataTransfer.items.add(file));
    mediaInput.files = dataTransfer.files;

    // Refresh the preview
    mediaInput.dispatchEvent(new Event('change'));

    // Close the editor modal
    closeImageEditorModal();
}


// Show Confirmation Modal
function showConfirmationModal(message, confirmCallback) {
    document.getElementById('confirmationMessage').textContent = message;
    const confirmButton = document.getElementById('confirmActionButton');
    confirmButton.onclick = confirmCallback;

    const confirmationModal = new bootstrap.Modal(document.getElementById('confirmationModal'));
    confirmationModal.show();
}

// Close Image Editor Modal
function closeImageEditorModal() {
    const imageEditorModal = bootstrap.Modal.getInstance(document.getElementById('imageEditorModal'));
    imageEditorModal.hide();
}

// Close Create Post Modal
function closeModal() {
    const createPostModal = bootstrap.Modal.getInstance(document.getElementById('createPostModal'));
    createPostModal.hide();
}

// Close Confirmation Modal
function closeConfirmationModal() {
    const modalElement = document.getElementById('confirmationModal');
    const confirmationModal = bootstrap.Modal.getInstance(modalElement);

    // Fix: blur any focused element inside the modal
    const activeElement = document.activeElement;
    if (activeElement && modalElement.contains(activeElement)) {
        activeElement.blur();
    }

    confirmationModal.hide();
}

// Function to check if there is content in the textfield or files are uploaded
function shouldConfirmExit() {
    const textarea = document.querySelector('.custom-textarea');
    const mediaInput = document.getElementById('mediaInput');
    const hasText = textarea.value.trim().length > 0;
    const hasMedia = existingFiles.length > 0;
    return hasText || hasMedia; // Return true if there is content, false otherwise
}

// Function to handle modal close
function handleModalClose() {
    if (shouldConfirmExit()) {
        confirmExitWithoutPosting(); // Show confirmation dialog if there is content
    } else {
        closeModal(); // Close the modal directly if there is no content
    }
}

// Confirm Exit Without Posting
function confirmExitWithoutPosting() {
    showConfirmationModal('Are you sure you want to exit without posting?', () => {
        resetForm();
        closeModal();
        closeConfirmationModal(); // Close the confirmation modal here
    });
}

// Reset Form
function resetForm() {
    document.getElementById('mediaPreview').innerHTML = '';
    document.getElementById('mediaInput').value = '';
    document.querySelector('textarea').value = '';
    existingFiles = []; // Clear existing files
}

// Post Content
function postContent() {
    alert('Post created successfully!');
    resetForm();
    closeModal();
}

// Update the close button and back button to use handleModalClose
document.querySelector('.btn-close-custom').onclick = handleModalClose;
document.querySelector('.btn-back').onclick = handleModalClose;

// Trigger Create Post Modal
document.getElementById('createPostTrigger').addEventListener('click', function () {
    const createPostModal = new bootstrap.Modal(document.getElementById('createPostModal'));
    createPostModal.show();
});

// Content Post Button Logic
document.addEventListener('DOMContentLoaded', function () {
    const textarea = document.querySelector('.custom-textarea');
    const mediaInput = document.getElementById('mediaInput');
    const postButton = document.querySelector('.post-button');

    // Function to check if the post button should be enabled
    function checkPostButtonState() {
        const hasText = textarea.value.trim().length > 0;
        const hasMedia = existingFiles.length > 0;
        postButton.disabled = !(hasText || hasMedia);
    }

    // Add event listeners
    textarea.addEventListener('input', checkPostButtonState);
    mediaInput.addEventListener('change', checkPostButtonState);

    // Initial check in case there's pre-filled content
    checkPostButtonState();
});


// update post
let currentEditPostId = null;

// Handle "Edit Post" button click
document.querySelectorAll('.edit-post-btn').forEach(button => {
    button.addEventListener('click', function () {
        currentEditPostId = this.dataset.postId;

        // Get the current post content
        const postCard = this.closest('.post_card');
        const postContent = postCard.querySelector('.card-caption p').innerText;

        // Populate modal
        document.getElementById('editPostContent').value = postContent;

        // Show modal
        const modal = new bootstrap.Modal(document.getElementById('editPostModal'));
        modal.show();
    });
});

// Handle Save Changes click
document.getElementById('saveEditBtn').addEventListener('click', function () {
    const updatedContent = document.getElementById('editPostContent').value.trim();

    if (!updatedContent) {
        alert("Content can't be empty!");
        return;
    }

    fetch(`/post/${currentEditPostId}/edit/`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': '{{ csrf_token }}'
        },
        body: JSON.stringify({ content: updatedContent })
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            // Update post content in the UI
            const postCard = document.querySelector(`.edit-post-btn[data-post-id="${currentEditPostId}"]`).closest('.post_card');
            postCard.querySelector('.card-caption p').innerText = updatedContent;

            // Close modal
            closeEditPostModal();
        } else {
            alert('Failed to update post.');
        }
    });
});

function closeEditPostModal() {
    const modalElement = document.getElementById('editPostModal');
    const editModal = bootstrap.Modal.getInstance(modalElement);

    const activeElement = document.activeElement;
    if (activeElement && modalElement.contains(activeElement)) {
        activeElement.blur(); // Remove focus to avoid accessibility warning
    }

    editModal.hide();
}
// Reusable deletePost function
function deletePost(postId, deleteUrl) {
    showConfirmationModal("Are you sure you want to delete this post?", function () {
        fetch(deleteUrl, {
            method: 'POST',
            headers: {
                'X-CSRFToken': '{{ csrf_token }}'
            }
        })
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                const postCard = document.querySelector(`.delete-post-btn[data-post-id="${postId}"]`).closest('.post_card');
                if (postCard) {
                    postCard.remove();
                }
                closeConfirmationModal();
            } else {
                alert('Failed to delete post.');
            }
        })
        .catch(error => {
            console.error("Delete error:", error);
            alert("Something went wrong while deleting.");
        });
    });
}

// Attach delete button listeners
document.querySelectorAll('.delete-post-btn').forEach(button => {
    button.addEventListener('click', function () {
        const postId = this.dataset.postId;
        const deleteUrl = this.dataset.postUrl;
        deletePost(postId, deleteUrl);
    });
});

// Carousel functionality
function prevSlide(carouselId) {
    const carousel = document.getElementById(carouselId);
    const items = carousel.querySelectorAll('.carousel-item');
    const indicators = carousel.querySelectorAll('.indicator');
    let activeIndex = 0;
    
    items.forEach((item, index) => {
        if (item.classList.contains('active')) {
            activeIndex = index;
            item.classList.remove('active');
            indicators[index].classList.remove('active');
        }
    });
    
    const newIndex = (activeIndex - 1 + items.length) % items.length;
    items[newIndex].classList.add('active');
    indicators[newIndex].classList.add('active');
}

function nextSlide(carouselId) {
    const carousel = document.getElementById(carouselId);
    const items = carousel.querySelectorAll('.carousel-item');
    const indicators = carousel.querySelectorAll('.indicator');
    let activeIndex = 0;
    
    items.forEach((item, index) => {
        if (item.classList.contains('active')) {
            activeIndex = index;
            item.classList.remove('active');
            indicators[index].classList.remove('active');
        }
    });
    
    const newIndex = (activeIndex + 1) % items.length;
    items[newIndex].classList.add('active');
    indicators[newIndex].classList.add('active');
}

function goToSlide(carouselId, index) {
    const carousel = document.getElementById(carouselId);
    const items = carousel.querySelectorAll('.carousel-item');
    const indicators = carousel.querySelectorAll('.indicator');
    
    items.forEach(item => item.classList.remove('active'));
    indicators.forEach(indicator => indicator.classList.remove('active'));
    
    items[index].classList.add('active');
    indicators[index].classList.add('active');
}

// Add touch support for mobile
document.querySelectorAll('.post-media-carousel').forEach(carousel => {
    let touchStartX = 0;
    let touchEndX = 0;
    
    carousel.addEventListener('touchstart', e => {
        touchStartX = e.changedTouches[0].screenX;
    }, {passive: true});
    
    carousel.addEventListener('touchend', e => {
        touchEndX = e.changedTouches[0].screenX;
        handleSwipe(carousel.id);
    }, {passive: true});
    
    function handleSwipe(carouselId) {
        if (touchEndX < touchStartX - 50) {
            nextSlide(carouselId); // Swipe left
        } else if (touchEndX > touchStartX + 50) {
            prevSlide(carouselId); // Swipe right
        }
    }
});
