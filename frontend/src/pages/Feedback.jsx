import { useState, useEffect, useCallback } from "react";
import apiClient from "../api/client";
import Navbar from "../components/Navbar";
import "./Feedback.css";

function Feedback() {
  const [rating, setRating] = useState(0);
  const [hoverRating, setHoverRating] = useState(0);
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);
  const [status, setStatus] = useState(null);
  const [history, setHistory] = useState([]);

  const userId = localStorage.getItem("user_id");

  const ratingDescriptions = {
    1: "1 - Very Poor",
    2: "2 - Poor",
    3: "3 - Average",
    4: "4 - Good",
    5: "5 - Excellent"
  };

  const loadHistory = useCallback(async () => {
    if (!userId) return;
    const res = await apiClient.get(`/api/feedback/${userId}`);
    if (Array.isArray(res.data)) {
      setHistory(res.data);
    }
  }, [userId]);

  useEffect(() => {
    if (!userId) return;
    let cancelled = false;
    apiClient
      .get(`/api/feedback/${userId}`)
      .then((res) => {
        if (!cancelled && Array.isArray(res.data)) {
          setHistory(res.data);
        }
      })
      .catch((e) => {
        console.warn("Could not load feedback history:", e);
      });
    return () => {
      cancelled = true;
    };
  }, [userId]);

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!rating) {
      setStatus({ type: "danger", text: "Please select a star rating between 1 and 5." });
      return;
    }

    if (!message.trim() || message.trim().length < 2) {
      setStatus({ type: "danger", text: "Please enter a feedback message (at least 2 characters)." });
      return;
    }

    setLoading(true);
    setStatus(null);

    try {
      const res = await apiClient.post("/api/feedback", {
        rating: rating,
        message: message.trim()
      });

      setStatus({
        type: "success",
        text: res.data.message || "Feedback submitted successfully! Thank you for your review."
      });
      setMessage("");
      setRating(0);
      setHoverRating(0);
      await loadHistory();
    } catch (err) {
      setStatus({
        type: "danger",
        text:
          err.response?.data?.message ||
          err.response?.data?.error ||
          "Failed to submit feedback. Please try again."
      });
    } finally {
      setLoading(false);
    }
  };

  const currentDisplayRating = hoverRating || rating;

  return (
    <div className="feedback-page">
      <Navbar />

      <main className="feedback-container">
        <div className="feedback-header">
          <h1 className="feedback-title">Patient Feedback &amp; Reviews</h1>
          <p className="feedback-subtitle">
            Share your experience to help our clinical team improve screening clarity and care delivery.
          </p>
        </div>

        <div className="feedback-card">
          <h2 className="feedback-card-title">Share Your Experience</h2>
          <p className="feedback-card-desc">
            Rate the screening experience and provide any remarks or suggestions.
          </p>

          {status && (
            <div className={`feedback-alert ${status.type}`} role="status">
              <span>{status.type === "success" ? "✓" : "⚠"}</span>
              <span>{status.text}</span>
            </div>
          )}

          <form onSubmit={handleSubmit}>
            <div className="rating-section">
              <div className="rating-stars">
                {[1, 2, 3, 4, 5].map((star) => (
                  <button
                    key={star}
                    type="button"
                    className={`star-btn ${star <= currentDisplayRating ? "active" : ""}`}
                    onClick={() => setRating(star)}
                    onMouseEnter={() => setHoverRating(star)}
                    onMouseLeave={() => setHoverRating(0)}
                    aria-label={`Rate ${star} stars`}
                  >
                    ★
                  </button>
                ))}
              </div>
              <div className="rating-text-label">
                {currentDisplayRating
                  ? ratingDescriptions[currentDisplayRating]
                  : "Tap a star to rate"}
              </div>
            </div>

            <div className="feedback-form-group">
              <label className="feedback-label" htmlFor="feedback-message">
                Your Feedback / Comments
              </label>
              <textarea
                id="feedback-message"
                className="feedback-textarea"
                rows="4"
                placeholder="Write your feedback regarding the screening usability or recommendations..."
                value={message}
                onChange={(e) => {
                  setMessage(e.target.value);
                  if (status) setStatus(null);
                }}
                required
              />
            </div>

            <button
              type="submit"
              className="feedback-submit-btn"
              disabled={loading}
            >
              {loading ? "Submitting Feedback..." : "Submit Feedback"}
            </button>
          </form>
        </div>

        <div className="feedback-history-card">
          <div className="feedback-history-header">
            <h2 className="feedback-history-title">Your Feedback History</h2>
            <span className="feedback-count-badge">
              {history.length} {history.length === 1 ? "review" : "reviews"}
            </span>
          </div>

          {history.length > 0 ? (
            <div className="feedback-list">
              {history.map((item) => (
                <div key={item.id} className="feedback-item">
                  <div className="feedback-item-top">
                    <span className="feedback-stars-display">
                      {"★".repeat(item.rating) + "☆".repeat(Math.max(0, 5 - item.rating))}
                    </span>
                    <span className="feedback-date">
                      {item.created_at
                        ? new Date(item.created_at).toLocaleDateString("en-US", {
                            month: "short",
                            day: "numeric",
                            year: "numeric"
                          })
                        : "Recent"}
                    </span>
                  </div>
                  <p className="feedback-item-message">{item.message}</p>
                </div>
              ))}
            </div>
          ) : (
            <div className="feedback-empty-state">
              No feedback submitted yet. Your reviews will appear here once submitted.
            </div>
          )}
        </div>
      </main>
    </div>
  );
}

export default Feedback;
