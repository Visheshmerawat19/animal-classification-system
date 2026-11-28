document.addEventListener("DOMContentLoaded", () => {
  const maxBytes = 10 * 1024 * 1024;
  const allowedExtensions = new Set(["jpg", "jpeg", "png", "webp"]);

  // Existing upload form on the classification page.
  const legacyInput = document.getElementById("imageInput");
  const legacyPreview = document.getElementById("preview");
  const legacyClear = document.getElementById("clearButton");
  const legacyDropzone = document.getElementById("dropzone");
  const legacyForm = document.getElementById("uploadForm");
  const legacyAnalyze = document.getElementById("analyzeButton");
  const legacyMessage = document.getElementById("uploadMessage");
  let legacyPreviewUrl = null;

  const legacyShowMessage = (text) => { if (legacyMessage) legacyMessage.textContent = text; };
  const legacyChooseFile = (file) => {
    if (!file || !legacyInput || !legacyPreview) return;
    const ext = file.name.split(".").pop().toLowerCase();
    if (!allowedExtensions.has(ext)) {
      legacyInput.value = "";
      legacyPreview.hidden = true;
      legacyShowMessage("Please choose a JPG, PNG or WEBP image.");
      return;
    }
    if (file.size > maxBytes) {
      legacyInput.value = "";
      legacyPreview.hidden = true;
      legacyShowMessage("This file is over 10 MB. Choose a smaller photo.");
      return;
    }
    if (legacyPreviewUrl) URL.revokeObjectURL(legacyPreviewUrl);
    legacyPreviewUrl = URL.createObjectURL(file);
    legacyPreview.onload = () => legacyShowMessage("");
    legacyPreview.onerror = () => {
      legacyPreview.hidden = true;
      legacyShowMessage("This file could not be opened as an image. Try another photo.");
    };
    legacyPreview.src = legacyPreviewUrl;
    legacyPreview.hidden = false;
    legacyShowMessage("");
  };

  legacyInput?.addEventListener("change", () => legacyChooseFile(legacyInput.files?.[0]));
  legacyClear?.addEventListener("click", () => {
    legacyInput.value = "";
    legacyPreview.removeAttribute("src");
    legacyPreview.hidden = true;
    legacyShowMessage("");
    if (legacyPreviewUrl) URL.revokeObjectURL(legacyPreviewUrl);
    legacyPreviewUrl = null;
  });
  ["dragenter", "dragover"].forEach((name) => legacyDropzone?.addEventListener(name, (event) => {
    event.preventDefault();
    legacyDropzone.classList.add("dragging");
  }));
  ["dragleave", "drop"].forEach((name) => legacyDropzone?.addEventListener(name, (event) => {
    event.preventDefault();
    legacyDropzone.classList.remove("dragging");
  }));
  legacyDropzone?.addEventListener("drop", (event) => {
    const file = event.dataTransfer.files[0];
    if (!file) return;
    const transfer = new DataTransfer();
    transfer.items.add(file);
    legacyInput.files = transfer.files;
    legacyChooseFile(file);
  });
  legacyForm?.addEventListener("submit", (event) => {
    if (!legacyInput.files?.length) {
      event.preventDefault();
      legacyShowMessage("Choose an image before continuing.");
    } else if (legacyAnalyze) {
      legacyAnalyze.disabled = true;
      legacyAnalyze.textContent = "Checking photo...";
    }
  });

  // Shared camera, gallery, and file-picker dialog.
  const dialog = document.getElementById("photoDialog");
  if (!dialog) return;
  const photoPlus = document.getElementById("photoPlus");
  const sourceButtons = [...dialog.querySelectorAll("[data-photo-source]")];
  const photoOptions = document.getElementById("photoOptions");
  const cameraPanel = document.getElementById("cameraPanel");
  const video = document.getElementById("cameraPreview");
  const captureButton = document.getElementById("captureButton");
  const captureReview = document.getElementById("captureReview");
  const capturedImage = document.getElementById("capturedImage");
  const retakeButton = document.getElementById("retakeButton");
  const useCapturedButton = document.getElementById("useCapturedButton");
  const selectedPhoto = document.getElementById("selectedPhoto");
  const modalImagePreview = document.getElementById("modalImagePreview");
  const modalFilename = document.getElementById("modalFilename");
  const modalCategory = document.getElementById("modalCategory");
  const photoError = document.getElementById("photoError");
  const galleryInput = document.getElementById("galleryInput");
  const browseInput = document.getElementById("browseInput");
  const analyzeButton = document.getElementById("analyzePhotoButton");
  const removePhotoButton = document.getElementById("removePhotoButton");
  const resultPanel = document.getElementById("photoResult");
  const resultStatus = document.getElementById("photoResultStatus");
  const resultTitle = document.getElementById("photoResultTitle");
  const resultMessage = document.getElementById("photoResultMessage");
  const resultConfidence = document.getElementById("photoResultConfidence");

  let selectedFile = null;
  let cameraStream = null;
  let cameraRequestId = 0;
  let modalPreviewUrl = null;
  let capturePreviewUrl = null;
  let lastOpener = null;

  const setError = (text = "") => { photoError.textContent = text; };
  const hideResult = () => {
    resultPanel.hidden = true;
    resultPanel.classList.remove("is-error");
    resultTitle.textContent = "";
    resultStatus.textContent = "CLASSIFICATION RESULT";
    resultMessage.textContent = "";
    resultConfidence.textContent = "";
  };
  const stopCamera = () => {
    cameraRequestId += 1;
    if (cameraStream) cameraStream.getTracks().forEach((track) => track.stop());
    cameraStream = null;
    if (video) video.srcObject = null;
  };
  const revokeModalPreview = () => {
    if (modalPreviewUrl) URL.revokeObjectURL(modalPreviewUrl);
    modalPreviewUrl = null;
    if (modalImagePreview) modalImagePreview.removeAttribute("src");
  };
  const clearCapturePreview = () => {
    if (capturePreviewUrl) URL.revokeObjectURL(capturePreviewUrl);
    capturePreviewUrl = null;
    if (capturedImage) capturedImage.removeAttribute("src");
  };
  const clearSelectedPhoto = () => {
    selectedFile = null;
    revokeModalPreview();
    selectedPhoto.hidden = true;
    analyzeButton.disabled = true;
    if (galleryInput) galleryInput.value = "";
    if (browseInput) browseInput.value = "";
    hideResult();
  };
  const resetCameraView = () => {
    video.hidden = false;
    captureButton.hidden = false;
    captureReview.hidden = true;
    clearCapturePreview();
  };
  const showOptions = () => {
    stopCamera();
    cameraPanel.hidden = true;
    photoPlus.hidden = true;
    photoOptions.hidden = false;
    clearSelectedPhoto();
    setError("");
  };
  const resetDialog = () => {
    stopCamera();
    clearCapturePreview();
    clearSelectedPhoto();
    setError("");
    photoPlus.hidden = false;
    photoOptions.hidden = true;
    cameraPanel.hidden = true;
    resetCameraView();
  };
  const openDialog = (opener) => {
    resetDialog();
    lastOpener = opener;
    dialog.showModal();
    photoPlus.focus();
  };
  const selectPhoto = (file) => {
    if (!file) return;
    const ext = file.name.split(".").pop().toLowerCase();
    const allowedMimeTypes = new Set(["image/jpeg", "image/png", "image/webp"]);
    if (!allowedExtensions.has(ext) || (file.type && !allowedMimeTypes.has(file.type))) {
      setError("Unsupported file type. Choose a JPG, JPEG, PNG or WEBP image.");
      return;
    }
    if (file.size > maxBytes) {
      setError("This photo is over 10 MB. Choose a smaller image.");
      return;
    }
    clearSelectedPhoto();
    selectedFile = file;
    modalPreviewUrl = URL.createObjectURL(file);
    modalImagePreview.onload = () => {
      photoOptions.hidden = true;
      cameraPanel.hidden = true;
      selectedPhoto.hidden = false;
      modalFilename.textContent = file.name;
      modalCategory.textContent = "Ready for automatic cattle or buffalo identification";
      analyzeButton.disabled = false;
      setError("");
    };
    modalImagePreview.onerror = () => {
      clearSelectedPhoto();
      photoOptions.hidden = false;
      setError("This file could not be opened as an image. Try another photo.");
    };
    modalImagePreview.src = modalPreviewUrl;
  };

  document.querySelectorAll("[data-open-photo]").forEach((button) => {
    button.addEventListener("click", (event) => {
      try {
        openDialog(button);
        event.preventDefault();
      } catch (error) {
        console.error("Photo dialog could not open; using the upload page instead.", error);
      }
    });
  });
  photoPlus.addEventListener("click", () => {
    photoPlus.hidden = true;
    photoOptions.hidden = false;
    sourceButtons[0].focus();
  });
  document.querySelectorAll("[data-close-photo]").forEach((button) => button.addEventListener("click", () => dialog.close()));
  document.querySelectorAll("[data-show-options]").forEach((button) => button.addEventListener("click", showOptions));
  dialog.addEventListener("click", (event) => { if (event.target === dialog) dialog.close(); });
  dialog.addEventListener("cancel", stopCamera);
  dialog.addEventListener("close", () => {
    resetDialog();
    lastOpener?.focus();
  });

  sourceButtons.forEach((button) => button.addEventListener("click", async () => {
    hideResult();
    setError("");
    const source = button.dataset.photoSource;
    if (source === "gallery" || source === "files") {
      stopCamera();
      const picker = source === "gallery" ? galleryInput : browseInput;
      picker.value = "";
      picker.click();
      return;
    }
    stopCamera();
    clearCapturePreview();
    photoOptions.hidden = true;
    cameraPanel.hidden = false;
    captureReview.hidden = true;
    video.hidden = false;
    captureButton.hidden = false;
    if (!navigator.mediaDevices?.getUserMedia) {
      setError("Camera access is not available in this browser. Choose Gallery or Browse Files instead.");
      return;
    }
    const requestId = ++cameraRequestId;
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: false,
        video: { facingMode: { ideal: "environment" }, width: { ideal: 1280 }, height: { ideal: 960 } }
      });
      if (requestId !== cameraRequestId || !dialog.open) {
        stream.getTracks().forEach((track) => track.stop());
        return;
      }
      cameraStream = stream;
      video.srcObject = cameraStream;
      await video.play();
    } catch (error) {
      stopCamera();
      if (error.name === "NotAllowedError" || error.name === "PermissionDeniedError") {
        setError("Camera permission was denied. Allow camera access in your browser settings, or choose a photo instead.");
      } else if (error.name === "NotFoundError" || error.name === "DevicesNotFoundError") {
        setError("No camera was found. Choose Gallery or Browse Files instead.");
      } else {
        setError("The camera could not be opened. Check browser permissions or choose a photo instead.");
      }
    }
  }));

  galleryInput.addEventListener("change", () => selectPhoto(galleryInput.files?.[0]));
  browseInput.addEventListener("change", () => selectPhoto(browseInput.files?.[0]));
  captureButton.addEventListener("click", () => {
    if (!video.videoWidth || !video.videoHeight) {
      setError("The camera is still starting. Please wait a moment and try again.");
      return;
    }
    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    canvas.getContext("2d").drawImage(video, 0, 0, canvas.width, canvas.height);
    canvas.toBlob((blob) => {
      if (!blob) {
        setError("The photo could not be captured. Please try again.");
        return;
      }
      selectedFile = new File([blob], `camera-photo-${Date.now()}.jpg`, { type: "image/jpeg" });
      clearCapturePreview();
      capturePreviewUrl = URL.createObjectURL(blob);
      capturedImage.src = capturePreviewUrl;
      video.hidden = true;
      captureButton.hidden = true;
      captureReview.hidden = false;
      setError("");
    }, "image/jpeg", 0.9);
    });
  retakeButton.addEventListener("click", () => {
    selectedFile = null;
    resetCameraView();
    setError("");
  });
  useCapturedButton.addEventListener("click", () => {
    const file = selectedFile;
    stopCamera();
    selectPhoto(file);
  });
  removePhotoButton.addEventListener("click", showOptions);

  analyzeButton.addEventListener("click", async () => {
    if (!selectedFile) {
      setError("Add a photo first.");
      return;
    }
    const formData = new FormData();
    formData.append("image", selectedFile, selectedFile.name);
    analyzeButton.disabled = true;
    analyzeButton.innerHTML = '<span class="loading-spinner" aria-hidden="true"></span>Analyzing photo...';
    setError("");
    hideResult();
    try {
      const response = await fetch(dialog.dataset.predictUrl, { method: "POST", body: formData });
      const result = await response.json();
      if (!response.ok) throw new Error(result.message || "The photo could not be analyzed.");
      resultStatus.textContent = result.success ? "CLASSIFIED" : "UNSUPPORTED IMAGE";
      resultTitle.textContent = result.success ? result.prediction : "Unsupported Image";
      resultMessage.textContent = result.success
        ? result.message
        : "Unsupported Image – Please upload a cattle or buffalo image.";
      resultConfidence.textContent = result.confidence == null ? "" : `${result.model_mode === "imagenet-baseline" ? "ImageNet score" : "Model confidence"}: ${result.confidence}%`;
      resultPanel.classList.toggle("is-error", !result.success);
      resultPanel.hidden = false;
    } catch (error) {
      setError(error.message || "The photo could not be analyzed. Please try again.");
    } finally {
      analyzeButton.disabled = false;
      analyzeButton.textContent = "Analyze Image";
    }
  });
});
