"""
build_dataset.py - builds data/dataset.csv (text, channel, label, source)

Real data (downloaded from GitHub):
  * SMS Spam Collection (5,574 real SMS)            -> source "real_sms"
  * Enron spam/ham emails (sampled 3,500 + 3,500)   -> source "real_email"
Synthetic data (public UPI-fraud data does not exist, so UPI and Indian bank/KYC
style messages are generated from many varied templates) -> source "synthetic"

Run from backend/:  python data/build_dataset.py
"""
import os, random, urllib.request, zipfile
import pandas as pd

random.seed(7)
HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw"); os.makedirs(RAW, exist_ok=True)
SMS_URL = "https://raw.githubusercontent.com/justmarkham/pycon-2016-tutorial/master/data/sms.tsv"
ENRON_URL = "https://raw.githubusercontent.com/MWiechmann/enron_spam_data/master/enron_spam_data.zip"


def fetch(url, name):
    path = os.path.join(RAW, name)
    if not os.path.exists(path):
        print("Downloading", name); urllib.request.urlretrieve(url, path)
    return path


def real_sms():
    d = pd.read_csv(fetch(SMS_URL, "sms.tsv"), sep="\t", header=None, names=["label", "text"])
    return pd.DataFrame({"text": d.text, "channel": "sms", "label": (d.label == "spam").astype(int), "source": "real_sms"})


def real_email(n_each=3500):
    z = fetch(ENRON_URL, "enron.zip")
    with zipfile.ZipFile(z) as zf:
        d = pd.read_csv(zf.open("enron_spam_data.csv"))
    d["text"] = (d["Subject"].fillna("") + ". " + d["Message"].fillna("")).str.replace(r"\s+", " ", regex=True).str[:800]
    d["label"] = (d["Spam/Ham"] == "spam").astype(int)
    d = d[d.text.str.len() > 20]
    parts = [d[d.label == k].sample(n_each, random_state=7) for k in (0, 1)]
    out = pd.concat(parts)
    return pd.DataFrame({"text": out.text, "channel": "email", "label": out.label, "source": "real_email"})


BANKS = ["SBI", "HDFC Bank", "ICICI Bank", "Axis Bank", "PNB", "Kotak", "Bank of Baroda"]
MERCH = ["Swiggy", "Zomato", "Amazon", "Flipkart", "BigBasket", "Uber", "IRCTC", "Jio", "Airtel", "Myntra"]
NAMES = ["Rahul", "Priya", "Amit", "Neha", "Rohit", "Sneha", "Vikas", "Pooja", "Karan", "Anjali"]
REAL = ["https://www.amazon.in", "https://www.flipkart.com", "https://www.sbi.co.in", "https://www.irctc.co.in", "https://www.swiggy.com", "https://www.phonepe.com", "https://meet.google.com", "https://www.hdfcbank.com", "https://www.linkedin.com", "https://www.zomato.com"]
BAD = ["secure-kyc-update.com", "acc0unt-verify.in", "bit.ly/3xKyc9", "upi-refund-portal.net", "claim-reward.top", "verify-bank-online.co", "tinyurl.com/kyc-now", "sbi-update-login.xyz"]


def vals():
    return dict(
        bank=random.choice(BANKS), merch=random.choice(MERCH), name=random.choice(NAMES),
        amt=random.choice([random.randint(10, 999), random.randint(1000, 99999)]),
        amt2=random.randint(500, 90000), ref=random.randint(10**8, 10**12), acct=random.randint(1000, 9999),
        otp=random.randint(100000, 999999), date=f"{random.randint(1, 28)}-{random.choice(['Jan', 'Mar', 'Jun', 'Aug', 'Nov'])}",
        rlink=random.choice(REAL),
        link="http://" + random.choice(BAD) + "/" + str(random.randint(100, 9999)),
    )

SCAM = [
 ("upi", "{name}@upi has sent a collect request of Rs {amt}. Approve to receive the money."),
 ("upi", "Congratulations! Rs {amt} cashback credited. Enter your UPI PIN at {link} to claim."),
 ("upi", "Your UPI ID will be blocked today. Verify now: {link}"),
 ("upi", "Refund of Rs {amt} pending for your failed transaction. Approve the request on GPay/PhonePe to receive it."),
 ("upi", "Scan this QR code to receive Rs {amt} in your account instantly. {link}"),
 ("upi", "{bank} UPI KYC expired. Update immediately or your account will be frozen: {link}"),
 ("upi", "Rs 1 verification payment request from {bank}. Approve to activate your UPI."),
 ("upi", "Paytm KYC pending! Share the OTP with our executive to avoid account block."),
 ("sms", "Dear {bank} customer, your account is suspended. Complete KYC at {link} immediately."),
 ("sms", "Your electricity will be disconnected tonight 9:30 PM. Pay Rs {amt} at {link}"),
 ("sms", "Aapka {bank} account band ho jayega. Abhi KYC update karein: {link}"),
 ("sms", "You have won Rs {amt}! Claim your prize at {link} before it expires."),
 ("sms", "Pre-approved loan of Rs {amt}. No documents needed. Apply now {link}"),
 ("sms", "Your SIM will be deactivated in 2 hours. Verify Aadhaar at {link}"),
 ("sms", "Part-time job: earn Rs {amt} daily from home. WhatsApp now {link}"),
 ("sms", "Your parcel is held at customs. Pay Rs {amt} fee at {link} to release it."),
 ("sms", "Income Tax refund of Rs {amt} approved. Claim at {link}"),
 ("sms", "{bank}: Rs {amt} debited at unknown merchant. If not you, click {link} to block your card."),
 ("email", "Subject: Action required: your {bank} account is locked. Dear customer, we detected unusual activity. Verify your identity within 24 hours at {link} or your account will be permanently closed."),
 ("email", "Subject: You've won! Dear winner, you have been selected to receive Rs {amt}. Click {link} to claim your reward now."),
 ("email", "Subject: Payment failed. Your Netflix payment failed. Update your billing details at {link} to avoid cancellation."),
 ("email", "Subject: Password expires today. Your email password expires in 24 hours. Keep the same password: {link}"),
 ("email", "Subject: Job offer. Work from home, earn Rs {amt} per week. Send your Aadhaar and bank details to confirm your selection."),
 ("email", "Subject: Pending refund of Rs {amt}. Our records show a refund is due. Submit your card number and CVV at {link}."),
]
LEGIT = [
 ("upi", "Payment successful. View your receipt: {rlink}/receipt/{ref}"),
 ("sms", "Your {merch} order #{acct} has shipped. Track it at {rlink}/track/{ref}"),
 ("sms", "Your {bank} e-statement is ready. Login via the official site {rlink}. Never share your OTP."),
 ("sms", "Your {merch} OTP is {otp}. Do not share it. For help visit {rlink}/help"),
 ("email", "Subject: Your {merch} order has shipped. Hi {name}, your order #{acct} is on its way. Track it here: {rlink}/track/{ref}"),
 ("email", "Subject: Meeting invite. Join our call tomorrow at 11 AM: {rlink}/j/{ref}"),
 ("email", "Subject: Invoice {acct}. Your invoice is available at {rlink}/invoice/{ref}. Thanks for your business."),
 ("upi", "You paid Rs {amt} to {merch} via UPI. UPI Ref No {ref}. Thank you."),
 ("upi", "Rs {amt} credited to your account from {name} via UPI. Ref {ref}."),
 ("upi", "Payment of Rs {amt} to {name} was successful. Transaction ID {ref}."),
 ("upi", "Your UPI mandate for {merch} of Rs {amt} per month has been created successfully."),
 ("upi", "Split request from {name}: Rs {amt} for dinner. Open your UPI app to review."),
 ("upi", "Rs {amt} debited from a/c XX{acct} to VPA {name}@okaxis on {date}. UPI Ref {ref}. Not you? Call your bank on the number printed on your card."),
 ("upi", "UPI transaction of Rs {amt} to {merch} failed. If debited, the amount will be refunded in 3-5 working days."),
 ("sms", "Your OTP is {otp}. Do not share it with anyone. Valid for 10 minutes. -{bank}"),
 ("sms", "Rs {amt} debited from A/c XX{acct} on {date} at {merch}. Avl Bal Rs {amt2}. -{bank}"),
 ("sms", "Rs {amt} credited to A/c XX{acct}. Avl Bal Rs {amt2}. -{bank}"),
 ("sms", "Your {merch} order has been delivered. Rate your experience in the app."),
 ("sms", "Your appointment with Dr. {name} is confirmed for tomorrow at 5 PM."),
 ("sms", "Reminder: your {merch} bill of Rs {amt} is due on {date}. Pay via the official app."),
 ("sms", "Bhai kal {merch} pe milte hain, 6 baje. Aa jana."),
 ("sms", "Hey {name}, are we still meeting tomorrow? Let me know."),
 ("sms", "Mom said dinner is ready, come home soon."),
 ("sms", "Your cab is arriving in 3 minutes. Driver {name}, vehicle DL1C{acct}."),
 ("sms", "Your recharge of Rs {amt} was successful. Thank you for choosing {merch}."),
 ("email", "Subject: Meeting tomorrow. Hi {name}, just confirming our meeting at 11 AM tomorrow. Please share the agenda beforehand."),
 ("email", "Subject: Your {merch} order is confirmed. Thank you for your order. It will arrive in 3-5 business days. Track it in the app."),
 ("email", "Subject: Monthly statement. Your {bank} statement for this month is available in net banking. We never ask for your password over email."),
 ("email", "Subject: Project report. Hi team, please find the attached report for Friday's review. Let me know your comments."),
 ("email", "Subject: Interview schedule. Dear {name}, your interview is scheduled for Monday at 10 AM. Please carry a copy of your resume."),
 ("email", "Subject: Invoice for services. Please find the invoice for Rs {amt} attached. Payment is due within 15 days via bank transfer."),
 ("email", "Subject: Lunch? Hey {name}, are you free for lunch on Thursday?"),
 ("email", "Subject: Welcome to {merch}. Your account is ready. If you did not sign up, you can ignore this email."),
]
COUNTS = {"upi": 500, "sms": 350, "email": 275}


def synthetic():
    rows = []
    for label, bank in ((1, SCAM), (0, LEGIT)):
        for ch, n in COUNTS.items():
            pool = [t for c, t in bank if c == ch]
            for _ in range(n):
                rows.append((random.choice(pool).format(**vals()), ch, label, "synthetic"))
    return pd.DataFrame(rows, columns=["text", "channel", "label", "source"])


if __name__ == "__main__":
    df = pd.concat([real_sms(), real_email(), synthetic()], ignore_index=True).drop_duplicates("text")
    df.to_csv(os.path.join(HERE, "dataset.csv"), index=False)
    print(f"Saved {len(df)} samples")
    print(df.groupby(["source", "label"]).size())
