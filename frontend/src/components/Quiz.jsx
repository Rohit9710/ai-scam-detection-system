import React, { useState } from "react";

const QS = [
  { m: "Your SBI account will be blocked today. Update KYC now: http://sbi-kyc-update.in", scam: true, why: "Banks don't block accounts over SMS links. Urgency + a look-alike domain is a classic phish." },
  { m: "Rs 250 debited for your Swiggy order. Not you? Contact support through the official app.", scam: false, why: "A plain transaction alert with no link and no demand for action." },
  { m: "UPI: You have a collect request of Rs 5000. Approve to receive the money.", scam: true, why: "Approving a collect request sends money OUT. You never approve anything to receive money." },
  { m: "Your OTP is 482913. Never share it with anyone, including bank staff.", scam: false, why: "A genuine OTP message warns you not to share it and asks nothing of you." },
  { m: "Congratulations! You won an iPhone. Pay Rs 99 delivery fee to claim.", scam: true, why: "Prize + small fee is an advance-fee scam. Real prizes never ask you to pay." },
];

export default function Quiz() {
  const [i, setI] = useState(0);
  const [pick, setPick] = useState(null);
  const [score, setScore] = useState(0);
  const done = i >= QS.length;
  const q = QS[i];

  function answer(isScam) {
    if (pick !== null) return;
    setPick(isScam);
    if (isScam === q.scam) setScore((s) => s + 1);
  }
  const next = () => { setI(i + 1); setPick(null); };
  const restart = () => { setI(0); setPick(null); setScore(0); };

  return (
    <section className="panel quiz">
      <h3 className="section-title">Can you spot the scam?</h3>
      {done ? (
        <div className="quiz-done">
          <div className="quiz-score">{score}/{QS.length}</div>
          <p>{score === QS.length ? "Perfect! You're scam-proof 🛡️" : score >= 3 ? "Nice — stay alert 👀" : "Keep practicing — scammers are sneaky."}</p>
          <button className="btn-primary" onClick={restart}>Play again</button>
        </div>
      ) : (
        <>
          <div className="quiz-progress"><span style={{ width: `${(i / QS.length) * 100}%` }} /></div>
          <p className="quiz-msg">“{q.m}”</p>
          <div className="quiz-btns">
            <button className="btn-danger" onClick={() => answer(true)}>🚨 Scam</button>
            <button className="btn-safe" onClick={() => answer(false)}>✅ Legit</button>
          </div>
          {pick !== null && (
            <div className={`quiz-fb ${pick === q.scam ? "ok" : "bad"}`}>
              <b>{pick === q.scam ? "Correct!" : "Not quite."}</b> {q.why}
              <button className="btn-ghost btn-small" onClick={next}>{i === QS.length - 1 ? "See score" : "Next →"}</button>
            </div>
          )}
        </>
      )}
    </section>
  );
}
