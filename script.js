(function () {
  "use strict";

  const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const mediaLists = {
    featuredPhotos: typeof featuredPhotos !== "undefined" && Array.isArray(featuredPhotos) ? featuredPhotos : [],
    galleryPhotos: typeof galleryPhotos !== "undefined" && Array.isArray(galleryPhotos) ? galleryPhotos : [],
    videos: typeof videos !== "undefined" && Array.isArray(videos) ? videos : [],
    storyMoments: typeof storyMoments !== "undefined" && Array.isArray(storyMoments) ? storyMoments : [],
  };
  const photosForCover = getMediaArray("featuredPhotos").concat(getMediaArray("galleryPhotos"));

  document.addEventListener("DOMContentLoaded", function () {
    setupCover();
    renderFeaturedPhotos();
    renderStoryMoments();
    renderGalleryPhotos();
    renderVideos();
    setupLightbox();
    setupScrollButtons();
    setupRevealEffects();
    setupMusicToggle();
  });

  function getMediaArray(name) {
    return mediaLists[name] || [];
  }

  function setupCover() {
    const cover = document.getElementById("coverImage");
    const coverPhoto = document.getElementById("coverPhoto");
    if (!cover && !coverPhoto) {
      return;
    }

    if (photosForCover.length > 0) {
      const coverSrc = photosForCover[0];
      if (cover) {
        cover.style.backgroundImage = "url('" + encodeURI(coverSrc) + "')";
        cover.classList.add("hero__image--photo");
      }
      if (coverPhoto) {
        coverPhoto.src = coverSrc;
        coverPhoto.hidden = false;
      }
    }
  }

  function renderFeaturedPhotos() {
    const container = document.getElementById("featuredPhotos");
    const empty = document.getElementById("featuredEmpty");
    if (!container) {
      return;
    }

    const items = getMediaArray("featuredPhotos");
    container.textContent = "";
    if (items.length === 0) {
      showEmpty(empty);
      return;
    }

    items.forEach(function (src, index) {
      const figure = document.createElement("figure");
      figure.className = "featured-photo reveal";

      const frame = document.createElement("div");
      frame.className = "featured-photo__frame";

      const img = document.createElement("img");
      img.src = src;
      img.alt = "精选照片 " + (index + 1);
      img.loading = "lazy";
      img.decoding = "async";
      img.tabIndex = 0;
      img.dataset.previewSrc = src;

      const caption = document.createElement("figcaption");
      const number = document.createElement("strong");
      number.textContent = String(index + 1).padStart(2, "0");

      const text = document.createElement("span");
      text.textContent = "端午见面的一帧";

      caption.appendChild(number);
      caption.appendChild(text);

      frame.appendChild(img);
      figure.appendChild(frame);
      figure.appendChild(caption);
      container.appendChild(figure);
    });

    setupRevealEffects(container);
  }

  function renderGalleryPhotos() {
    const container = document.getElementById("galleryPhotos");
    const empty = document.getElementById("galleryEmpty");
    if (!container) {
      return;
    }

    const items = getMediaArray("galleryPhotos");
    container.textContent = "";
    if (items.length === 0) {
      showEmpty(empty);
      return;
    }

    items.forEach(function (src, index) {
      const button = document.createElement("button");
      button.className = "gallery-item reveal";
      button.type = "button";
      button.dataset.previewSrc = src;
      button.setAttribute("aria-label", "打开照片 " + (index + 1));

      const img = document.createElement("img");
      img.src = src;
      img.alt = "照片 " + (index + 1);
      img.loading = "lazy";
      img.decoding = "async";

      const number = document.createElement("span");
      number.className = "gallery-item__number";
      number.textContent = String(index + 1).padStart(2, "0");

      button.appendChild(img);
      button.appendChild(number);
      container.appendChild(button);
    });

    setupRevealEffects(container);
  }

  function renderStoryMoments() {
    const container = document.getElementById("storyMoments");
    const empty = document.getElementById("storyEmpty");
    if (!container) {
      return;
    }

    const items = getMediaArray("storyMoments");
    container.textContent = "";
    if (items.length === 0) {
      showEmpty(empty);
      return;
    }

    items.forEach(function (item, index) {
      const article = document.createElement("article");
      article.className = "story-card reveal";

      const media = document.createElement("div");
      media.className = "story-card__media";

      if (item.type === "video") {
        const video = document.createElement("video");
        video.src = item.src;
        video.controls = true;
        video.preload = "metadata";
        video.playsInline = true;
        video.setAttribute("aria-label", item.title || "重要节点视频 " + (index + 1));
        media.appendChild(video);
      } else {
        const button = document.createElement("button");
        button.className = "story-card__preview";
        button.type = "button";
        button.dataset.previewSrc = item.src;
        button.setAttribute("aria-label", "打开重要节点照片 " + (index + 1));

        const img = document.createElement("img");
        img.src = item.src;
        img.alt = item.title || "重要节点照片 " + (index + 1);
        img.loading = "lazy";
        img.decoding = "async";

        button.appendChild(img);
        media.appendChild(button);
      }

      const body = document.createElement("div");
      body.className = "story-card__body";

      const meta = document.createElement("p");
      meta.className = "story-card__meta";
      meta.textContent = String(index + 1).padStart(2, "0") + " / " + (item.tag || "留给这一刻");

      const title = document.createElement("h3");
      title.textContent = item.title || "待补充的小标题";

      const subtitle = document.createElement("p");
      subtitle.className = "story-card__subtitle";
      subtitle.textContent = item.subtitle || "可以补充这个瞬间的时间感。";

      const text = document.createElement("p");
      text.className = "story-card__text";
      text.textContent = item.text || "这里预留一小段关于这个瞬间的描述。";

      body.appendChild(meta);
      body.appendChild(title);
      body.appendChild(subtitle);
      body.appendChild(text);
      article.appendChild(media);
      article.appendChild(body);
      container.appendChild(article);
    });

    setupRevealEffects(container);
  }

  function renderVideos() {
    const container = document.getElementById("videoList");
    const empty = document.getElementById("videoEmpty");
    if (!container) {
      return;
    }

    const items = getMediaArray("videos");
    container.textContent = "";
    if (items.length === 0) {
      showEmpty(empty);
      return;
    }

    items.forEach(function (src, index) {
      const article = document.createElement("article");
      article.className = "video-card reveal";

      const video = document.createElement("video");
      video.src = src;
      video.controls = true;
      video.preload = "metadata";
      video.playsInline = true;
      video.setAttribute("aria-label", "视频 " + (index + 1));

      article.appendChild(video);
      container.appendChild(article);
    });

    setupRevealEffects(container);
  }

  function showEmpty(element) {
    if (element) {
      element.hidden = false;
    }
  }

  function setupLightbox() {
    const lightbox = document.getElementById("photoPreview");
    if (!lightbox) {
      return;
    }

    const image = lightbox.querySelector(".lightbox__image");
    const closeButton = lightbox.querySelector("[data-preview-close]");
    const prevButton = lightbox.querySelector("[data-preview-prev]");
    const nextButton = lightbox.querySelector("[data-preview-next]");
    const counter = lightbox.querySelector("[data-preview-counter]");
    let lastFocusedElement = null;
    let previewItems = [];
    let currentIndex = -1;
    let closeTimer = 0;

    document.addEventListener("click", function (event) {
      const target = event.target.closest("[data-preview-src]");
      if (!target) {
        return;
      }

      refreshPreviewItems();
      currentIndex = previewItems.indexOf(target);
      if (currentIndex < 0) {
        currentIndex = 0;
      }
      openPreviewAt(currentIndex, target);
    });

    document.addEventListener("keydown", function (event) {
      const target = event.target;
      if ((event.key === "Enter" || event.key === " ") && target.matches("img[data-preview-src]")) {
        event.preventDefault();
        refreshPreviewItems();
        currentIndex = previewItems.indexOf(target);
        openPreviewAt(currentIndex < 0 ? 0 : currentIndex, target);
      }

      if (event.key === "Escape" && !lightbox.hidden) {
        closePreview();
      }

      if (!lightbox.hidden && event.key === "ArrowLeft") {
        event.preventDefault();
        showAdjacentPreview(-1);
      }

      if (!lightbox.hidden && event.key === "ArrowRight") {
        event.preventDefault();
        showAdjacentPreview(1);
      }
    });

    lightbox.addEventListener("click", function (event) {
      if (event.target === lightbox) {
        closePreview();
      }
    });

    if (closeButton) {
      closeButton.addEventListener("click", closePreview);
    }

    if (prevButton) {
      prevButton.addEventListener("click", function () {
        showAdjacentPreview(-1);
      });
    }

    if (nextButton) {
      nextButton.addEventListener("click", function () {
        showAdjacentPreview(1);
      });
    }

    function refreshPreviewItems() {
      previewItems = Array.prototype.slice.call(document.querySelectorAll("[data-preview-src]"));
    }

    function openPreviewAt(index, trigger) {
      const item = previewItems[index];
      if (!item || !image) {
        return;
      }

      const mediaElement = item.querySelector("img") || item;
      const src = item.dataset.previewSrc;
      lastFocusedElement = trigger;
      window.clearTimeout(closeTimer);
      image.src = src;
      image.alt = mediaElement.alt || item.getAttribute("aria-label") || "照片预览";
      lightbox.hidden = false;
      document.body.classList.add("is-preview-open");
      updatePreviewControls();
      window.requestAnimationFrame(function () {
        lightbox.classList.add("is-active");
      });
      if (closeButton) {
        closeButton.focus();
      }
    }

    function showAdjacentPreview(direction) {
      if (previewItems.length === 0) {
        refreshPreviewItems();
      }
      if (previewItems.length === 0) {
        return;
      }

      currentIndex = (currentIndex + direction + previewItems.length) % previewItems.length;
      openPreviewAt(currentIndex, previewItems[currentIndex]);
    }

    function updatePreviewControls() {
      const hasMultiple = previewItems.length > 1;
      if (prevButton) {
        prevButton.hidden = !hasMultiple;
      }
      if (nextButton) {
        nextButton.hidden = !hasMultiple;
      }
      if (counter) {
        counter.textContent = previewItems.length > 0 ? currentIndex + 1 + " / " + previewItems.length : "";
      }
    }

    function closePreview() {
      lightbox.classList.remove("is-active");
      document.body.classList.remove("is-preview-open");
      closeTimer = window.setTimeout(function () {
        lightbox.hidden = true;
        image.removeAttribute("src");
        if (lastFocusedElement && typeof lastFocusedElement.focus === "function") {
          lastFocusedElement.focus();
        }
      }, prefersReducedMotion ? 0 : 180);
    }
  }

  function setupScrollButtons() {
    const floatingTopButtons = Array.prototype.slice.call(document.querySelectorAll("[data-floating-top]"));
    floatingTopButtons.forEach(function (button) {
      button.hidden = false;
    });

    function updateFloatingTop() {
      const shouldShow = window.scrollY > 520;
      floatingTopButtons.forEach(function (button) {
        button.classList.toggle("is-visible", shouldShow);
      });
    }

    document.addEventListener("click", function (event) {
      const scrollButton = event.target.closest("[data-scroll-target]");
      const topButton = event.target.closest("[data-back-top]");

      if (scrollButton) {
        const target = document.querySelector(scrollButton.dataset.scrollTarget);
        if (target) {
          target.scrollIntoView({ behavior: prefersReducedMotion ? "auto" : "smooth" });
        }
      }

      if (topButton) {
        window.scrollTo({ top: 0, behavior: prefersReducedMotion ? "auto" : "smooth" });
      }
    });

    if (floatingTopButtons.length > 0) {
      updateFloatingTop();
      window.addEventListener("scroll", updateFloatingTop, { passive: true });
    }
  }

  function setupRevealEffects(scope) {
    const root = scope || document;
    const elements = Array.prototype.slice.call(root.querySelectorAll(".reveal")).filter(function (element) {
      return element.dataset.revealBound !== "true";
    });
    if (elements.length === 0) {
      return;
    }

    if (prefersReducedMotion || !("IntersectionObserver" in window)) {
      elements.forEach(function (element) {
        element.dataset.revealBound = "true";
        element.classList.add("is-visible");
      });
      return;
    }

    document.documentElement.classList.add("js-enhanced");

    const observer = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.12 }
    );

    elements.forEach(function (element, index) {
      if (!element.classList.contains("is-visible")) {
        element.dataset.revealBound = "true";
        element.classList.add("will-reveal");
        if (
          element.classList.contains("gallery-item") ||
          element.classList.contains("featured-photo") ||
          element.classList.contains("story-card") ||
          element.classList.contains("video-card") ||
          element.parentElement && element.parentElement.classList.contains("timeline")
        ) {
          element.style.setProperty("--reveal-delay", Math.min(index % 12, 9) * 44 + "ms");
        } else if (element.classList.contains("section__heading")) {
          element.style.setProperty("--reveal-delay", "80ms");
        }
        observer.observe(element);
        window.setTimeout(function () {
          element.classList.add("is-visible");
          observer.unobserve(element);
        }, 3500);
      }
    });
  }

  function setupMusicToggle() {
    const button = document.querySelector("[data-music-toggle]");
    if (!button) {
      return;
    }

    const musicPath = "music/bgm.mp3";
    const audio = new Audio();
    audio.loop = true;
    audio.preload = "metadata";

    audio.addEventListener(
      "canplay",
      function () {
        button.hidden = false;
      },
      { once: true }
    );

    audio.addEventListener(
      "error",
      function () {
        button.hidden = true;
      },
      { once: true }
    );

    button.addEventListener("click", function () {
      if (audio.paused) {
        audio.play().then(function () {
          button.textContent = "暂停音乐";
          button.setAttribute("aria-pressed", "true");
        }).catch(function () {
          button.textContent = "播放音乐";
          button.setAttribute("aria-pressed", "false");
        });
      } else {
        audio.pause();
        button.textContent = "播放音乐";
        button.setAttribute("aria-pressed", "false");
      }
    });

    audio.src = musicPath;
    audio.load();
  }
})();
