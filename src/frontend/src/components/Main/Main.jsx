import React, { useContext, useState } from "react";
import "./Main.css";
import { Context } from "../../context/context";
import { assets } from "../../assets/assets/assets";

const Main = () => {
  const {
    showResult,
    onSent,
    recentPrompt,
    loading,
    resultData,
    input,
    setInput,
    handleKeyPress,
    games, // coming from context.jsx
  } = useContext(Context);

  // just to remember which game got feedback
  const [feedbackDone, setFeedbackDone] = useState({});

  const sendFeedback = async (game, rating, idx) => {
    try {
      await fetch("http://127.0.0.1:8000/api/feedback", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          user_id: "demo-user",
          appid: game.appid || 0,
          rating,
          comment: rating >= 4 ? "Good recommendation" : "Not relevant",
        }),
      });
      // mark this card as done
      setFeedbackDone((prev) => ({ ...prev, [idx]: true }));
    } catch (err) {
      console.error("feedback failed", err);
    }
  };

  return (
    <div className="main">
      {/* your simple top bar */}
      <div className="nav">
        <div className="profile">
          <img src={assets.user_icon} alt="User" />
        </div>
      </div>

      <div className="main-container">
        {!showResult ? (
          <div className="empty-state">
            <h1>Welcome 👋</h1>
            <p>Ask for game recommendations or explore trending titles.</p>
          </div>
        ) : (
          <div className="result">
            <div className="result-title">
              <div className="profile-sm">
                <img src={assets.user_icon} alt="user" />
              </div>
              <p>{recentPrompt}</p>
            </div>

            <div className="result-data">
              {loading ? (
                <div className="loader">
                  <hr />
                  <hr />
                  <hr />
                </div>
              ) : (
                <>
                  {/* this is your normal AI text */}
                  <p dangerouslySetInnerHTML={{ __html: resultData }}></p>

                  {/* and here we show the games from backend */}
                  {games && games.length > 0 && (
                    <div className="game-results" style={{ marginTop: "1rem" }}>
                      <h3>Recommended games</h3>
                      <div className="game-cards">
                        {games.map((g, idx) => (
                          <div key={idx} className="game-card">
                            <h4>{g.title}</h4>
                            {g.reason && <p>{g.reason}</p>}
                            {g.tags && g.tags.length > 0 && (
                              <p className="game-tags">{g.tags.join(", ")}</p>
                            )}

                            <div className="feedback-actions">
                              {!feedbackDone[idx] ? (
                                <>
                                  <button onClick={() => sendFeedback(g, 5, idx)}>
                                    👍
                                  </button>
                                  <button onClick={() => sendFeedback(g, 1, idx)}>
                                    👎
                                  </button>
                                </>
                              ) : (
                                <span className="feedback-done">
                                  Thanks for the feedback ❤️
                                </span>
                              )}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </>
              )}
            </div>
          </div>
        )}

        {/* bottom input stays as you had it */}
        <div className="main-bottom">
          <div className="search-box">
            <input
              onChange={(e) => setInput(e.target.value)}
              onKeyUp={handleKeyPress}
              value={input}
              type="text"
              placeholder="Type your prompt here..."
            />
            {input ? (
              <img onClick={() => onSent()} src={assets.send_icon} alt="Send" className="send-btn" />
            ) : null}
          </div>
          <p className="bottom-info">
            Note: AI recommendations may vary — verify game details independently.
          </p>
        </div>
      </div>
    </div>
  );
};

export default Main;
