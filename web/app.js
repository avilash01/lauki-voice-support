(() => {
  const $ = (selector) => document.querySelector(selector);
  const startButton = $("#start-call");
  const endButton = $("#end-call");
  const muteButton = $("#mute-call");
  const callTitle = $("#call-title");
  const callHint = $("#call-hint");
  const callLabel = $("#call-label");
  const durationLabel = $("#call-duration");
  const transcript = $("#transcript");
  const toast = $("#toast");
  let room = null;
  let timer = null;
  let connectedAt = 0;
  let muted = false;
  let connecting = false;
  let toastTimer = null;
  const transcriptNodes = new Map();
  const topicCards = Array.from(document.querySelectorAll(".topic-card"));
  let selectedTopic = null;

  $("#year").textContent = new Date().getFullYear();

  function notify(message) {
    toast.textContent = message;
    toast.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toast.classList.remove("show"), 3600);
  }

  function setCallStatus(label, title, hint) {
    callLabel.textContent = label;
    callTitle.textContent = title;
    callHint.textContent = hint;
  }

  function topicName(button) {
    return button.querySelector("strong").textContent.trim();
  }

  function selectTopic(button, persist = true) {
    selectedTopic = button.dataset.topic || "other";
    topicCards.forEach((card) => {
      const selected = card === button;
      card.classList.toggle("selected", selected);
      card.setAttribute("aria-pressed", String(selected));
    });
    if (persist) {
      try {
        localStorage.setItem("lauki-support-topic", selectedTopic);
      } catch (error) {
        console.debug("Topic preference could not be saved", error);
      }
    }
    callHint.textContent = "Ready to help you with " + topicName(button).toLowerCase() + ". Start a conversation and tell me more.";
  }

  try {
    const savedTopic = localStorage.getItem("lauki-support-topic");
    const savedCard = topicCards.find((card) => card.dataset.topic === savedTopic);
    if (savedCard) selectTopic(savedCard, false);
  } catch (error) {
    console.debug("Saved topic could not be restored", error);
  }

  function updateDuration() {
    const seconds = Math.floor((Date.now() - connectedAt) / 1000);
    durationLabel.textContent = String(Math.floor(seconds / 60)).padStart(2, "0") + ":" + String(seconds % 60).padStart(2, "0");
  }

  function appendTranscript(text, speaker, key, final) {
    if (!text.trim()) return;
    const empty = transcript.querySelector(".transcript-empty");
    if (empty) empty.remove();

    let entry = transcriptNodes.get(key);
    if (!entry) {
      const item = document.createElement("div");
      item.className = "transcript-message " + (speaker === "You" ? "user" : "");
      const label = document.createElement("span");
      label.className = "speaker";
      label.textContent = speaker;
      const content = document.createElement("span");
      item.append(label, content);
      transcript.appendChild(item);
      entry = { item, content };
      transcriptNodes.set(key, entry);
    }
    entry.content.textContent = text;
    if (final) transcriptNodes.delete(key);
    transcript.scrollTop = transcript.scrollHeight;
    $("#notes-indicator").classList.add("active");
    $("#notes-indicator").innerHTML = "<i></i> Live";
  }

  function resetTranscript() {
    transcriptNodes.clear();
    transcript.innerHTML = '<div class="transcript-empty"><span class="note-wave">〰</span><p>Your conversation will appear here as you speak.</p></div>';
    $("#notes-indicator").classList.remove("active");
    $("#notes-indicator").innerHTML = "<i></i> Waiting";
  }

  async function endConversation() {
    connecting = false;
    clearInterval(timer);
    timer = null;
    if (room) {
      const activeRoom = room;
      room = null;
      await activeRoom.disconnect();
    }
    document.querySelectorAll(".remote-audio").forEach((node) => node.remove());
    document.body.classList.remove("is-live", "is-speaking");
    $("#voice-stage").classList.remove("is-speaking", "is-live");
    $("#name-field").classList.remove("hidden");
    startButton.classList.remove("hidden");
    $("#call-controls").classList.add("hidden");
    startButton.disabled = false;
    startButton.querySelector("span:nth-child(2)").textContent = "Start a conversation";
    durationLabel.textContent = "00:00";
    setCallStatus("READY WHEN YOU ARE", "Hi there. What can we help you with today.", selectedTopic
      ? "Your selected topic is " + topicName(topicCards.find((card) => card.dataset.topic === selectedTopic)) + ". Start a conversation when you are ready."
      : "Tap the button below and tell us what you need.");
    muted = false;
    muteButton.innerHTML = '<svg viewBox="0 0 24 24"><rect x="9" y="3" width="6" height="12" rx="3"></rect><path d="M5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v3m-3 0h6"></path></svg><span>Mute</span>';
    resetTranscript();
  }

  async function startConversation() {
    if (room) return;
    if (!window.LivekitClient) {
      notify("The voice connection library did not load. Please refresh and try again.");
      return;
    }

    connecting = true;
    startButton.disabled = true;
    startButton.querySelector("span:nth-child(2)").textContent = "Connecting securely…";
    callLabel.textContent = "PREPARING YOUR CALL";
    callTitle.textContent = "One moment, please.";
    callHint.textContent = "Waking your voice assistant and checking your microphone.";

    try {
      const response = await fetch("/api/session", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: $("#guest-name").value.trim() || "Guest",
          topic: selectedTopic || "other",
        }),
      });
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(payload.detail || "We couldn't start your call right now.");

      const { Room, RoomEvent, Track } = window.LivekitClient;
      const activeRoom = new Room({ adaptiveStream: true, dynacast: true });
      room = activeRoom;

      activeRoom.on(RoomEvent.TrackSubscribed, (track) => {
        if (track.kind === Track.Kind.Audio) {
          const audio = track.attach();
          audio.classList.add("remote-audio");
          audio.autoplay = true;
          audio.setAttribute("playsinline", "");
          document.body.appendChild(audio);
          audio.play().catch(() => notify("Tap anywhere to hear the assistant."));
          document.body.classList.add("is-speaking");
        }
      });
      activeRoom.on(RoomEvent.TrackUnsubscribed, (track) => {
        track.detach().forEach((node) => node.remove());
        if (!activeRoom.remoteParticipants.size) document.body.classList.remove("is-speaking");
      });
      activeRoom.on(RoomEvent.ActiveSpeakersChanged, (speakers) => {
        const agentSpeaking = speakers.some((speaker) => speaker.identity !== activeRoom.localParticipant.identity);
        document.body.classList.toggle("is-speaking", agentSpeaking);
      });
      activeRoom.on(RoomEvent.ParticipantConnected, () => {
        setCallStatus("CONNECTED", "You're in good hands.", "Your Lauki assistant is joining the conversation.");
      });
      activeRoom.on(RoomEvent.Disconnected, () => {
        if (room === activeRoom) endConversation();
      });

      activeRoom.registerTextStreamHandler("lk.transcription", async (reader) => {
        try {
          const text = await reader.readAll();
          const attributes = reader.info.attributes || {};
          if (!attributes["lk.transcribed_track_id"]) return;
          const trackId = attributes["lk.transcribed_track_id"];
          const localTrackIds = Array.from(activeRoom.localParticipant.trackPublications.values()).map((item) => item.trackSid);
          const speaker = localTrackIds.includes(trackId) ? "You" : "Lauki";
          const segmentId = attributes["lk.segment_id"] || reader.info.id;
          const final = attributes["lk.transcription_final"] === "true";
          appendTranscript(text, speaker, speaker + "-" + segmentId, final);
        } catch (error) {
          console.debug("Transcription stream ended", error);
        }
      });

      await activeRoom.connect(payload.serverUrl, payload.participantToken);
      await activeRoom.startAudio().catch(() => {});
      await activeRoom.localParticipant.setMicrophoneEnabled(true);

      $("#name-field").classList.add("hidden");
      startButton.classList.add("hidden");
      $("#call-controls").classList.remove("hidden");
      document.body.classList.add("is-live");
      $("#voice-stage").classList.add("is-live");
      setCallStatus("YOU'RE CONNECTED", "I'm listening.", "Go ahead — tell me what you need.");
      connectedAt = Date.now();
      updateDuration();
      timer = setInterval(updateDuration, 1000);
    } catch (error) {
      connecting = false;
      console.error(error);
      if (room) {
        await room.disconnect().catch(() => {});
        room = null;
      }
      startButton.disabled = false;
      startButton.querySelector("span:nth-child(2)").textContent = "Start a conversation";
      setCallStatus("READY WHEN YOU ARE", "Let's try that again.", error.message || "Check your connection and try again.");
      notify(error.message || "We couldn't connect. Please try again.");
    }
  }

  startButton.addEventListener("click", startConversation);
  endButton.addEventListener("click", endConversation);
  muteButton.addEventListener("click", async () => {
    if (!room) return;
    muted = !muted;
    try {
      await room.localParticipant.setMicrophoneEnabled(!muted);
      muteButton.innerHTML = muted
        ? '<svg viewBox="0 0 24 24"><rect x="9" y="3" width="6" height="12" rx="3"></rect><path d="M5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v3m-3 0h6"></path><path d="m4 4 16 16"></path></svg><span>Unmute</span>'
        : '<svg viewBox="0 0 24 24"><rect x="9" y="3" width="6" height="12" rx="3"></rect><path d="M5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v3m-3 0h6"></path></svg><span>Mute</span>';
    } catch {
      muted = !muted;
      notify("We couldn't change your microphone setting.");
    }
  });

  topicCards.forEach((button) => {
    button.addEventListener("click", () => {
      if (room || connecting) {
        notify(connecting ? "Wait for the call to connect before changing topics." : "End the current call before changing topics.");
        return;
      }
      selectTopic(button);
      startButton.focus();
    });
  });

  window.addEventListener("beforeunload", () => {
    if (room) room.disconnect();
  });
})();
