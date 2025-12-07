// src/components/Sidebar/Sidebar.jsx
import React, { useContext, useState, useEffect } from "react";
import "./Sidebar.css";
import { assets } from "../../assets/assets/assets";
import { Context } from "../../context/context";

const Sidebar = () => {
  const [extended, setExtended] = useState(false);
  const [recs, setRecs] = useState([]);

  const {
    prevPrompts,
    newChat,
    setInput,
    loadConversation, // ✅ NEW: provided by context
  } = useContext(Context);

  useEffect(() => {
    const fetchRecs = async () => {
      try {
        const res = await fetch(
          "http://127.0.0.1:8000/api/recommendations/demo-user"
        );
        const data = await res.json();
        setRecs(data.recommendations || []);
      } catch (err) {
        console.error("failed to load recommendations", err);
      }
    };
    fetchRecs();
  }, []);

  const handleRecClick = (title) => {
    // Just pre-fill the input with a follow-up question.
    setInput(`Tell me more about ${title}`);
  };

  const handleRecentClick = (index) => {
    // ✅ Switch active conversation when a recent item is clicked
    loadConversation(index);
  };

  return (
    <div className="sidebar">
      <div className="top">
        <img
          onClick={() => setExtended(!extended)}
          src={assets.menu_icon}
          alt=""
          className="menu"
        />

        <div onClick={() => newChat()} className="new-chat">
          <img src={assets.plus_icon} alt="" />
          {extended ? <p>New Chat</p> : null}
        </div>

        {extended ? (
          <>
            <div className="recent">
              <p className="recent-title">Recent</p>
              {prevPrompts.map((item, index) => (
                <div
                  key={index}
                  className="recent-entry"
                  onClick={() => handleRecentClick(index)} // ✅ now clickable
                >
                  <img src={assets.message_icon} alt="" />
                  <p>{item.slice(0, 18)}...</p>
                </div>
              ))}
            </div>

            <div className="recs">
              <p className="recent-title">Your recommendations</p>
              {recs.length === 0 ? (
                <p className="muted">No recommendations yet.</p>
              ) : (
                recs.map((r, idx) => (
                  <div
                    key={idx}
                    className="recent-entry rec-entry"
                    onClick={() => handleRecClick(r.title)}
                  >
                    <img src={assets.message_icon} alt="" />
                    <p>{r.title}</p>
                  </div>
                ))
              )}
            </div>
          </>
        ) : null}
      </div>

      <div className="bottom">
        <div className="bottom-item recent-entry">
          <img src={assets.question_icon} alt="" />
          {extended ? <p>Help</p> : null}
        </div>
        <div className="bottom-item recent-entry">
          <img src={assets.history_icon} alt="" />
          {extended ? <p>Activity</p> : null}
        </div>
        <div className="bottom-item recent-entry">
          <img src={assets.setting_icon} alt="" />
          {extended ? <p>Setting</p> : null}
        </div>
      </div>
    </div>
  );
};

export default Sidebar;
