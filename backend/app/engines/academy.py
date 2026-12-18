"""Versioned educational content. Scenario choices contain no active links."""
from decimal import Decimal, ROUND_CEILING

from app.engines.life import amount

VERSION = "academy-v1"
# Title, plain-language principle, worked example, reflection prompt and discovery terms.
LESSONS = {
    "reserves": (
        "Emergency reserves",
        "Liquidity means being able to meet a bill when it comes due. Cash can be used immediately. Selling an investment can take time and its value can change.",
        "A household with INR 60,000 in cash pays a bill of INR 40,000. It has INR 20,000 left for the next unexpected expense.",
        "How many months of essentials could the remaining cash cover?",
        "emergency fund liquidity buffer cash reserve savings budget expenses"),
    "debt": (
        "Loans and credit cards",
        "Borrowing preserves cash today and creates a liability. Principal is the sum owed. Interest and fees can make total repayment higher than the amount borrowed.",
        "Charging an INR 40,000 bill to a card adds INR 40,000 to debt before interest. Paying only the minimum may leave a balance subject to interest.",
        "Compare the repayment schedule, fees and total cost of borrowing.",
        "debt credit cards loan principal emi borrowing liability liabilities"),
    "compound": (
        "Compound interest",
        "With compounding, later returns apply to both the original amount and earlier returns. The rate, frequency and time invested all affect the result.",
        "At a fictional fixed 5% per year, INR 1,000 grows to INR 1,050 after one year and INR 1,102.50 after two, before fees or taxes.",
        "What changes when the second year starts with a larger balance?",
        "compound interest compounding returns growth"),
    "inflation": (
        "Inflation and purchasing power",
        "Inflation measures a rise in prices across a basket of goods and services. A higher account balance can still buy less if prices grow faster.",
        "If a basket rises from INR 100 to INR 106 while savings grow to INR 104, the same basket is now out of reach.",
        "Which of your simulated goals would be sensitive to rising prices?",
        "inflation purchasing power prices nominal real"),
    "funds": (
        "Mutual funds and SIPs",
        "A mutual fund pools investments into a portfolio. A systematic investment plan (SIP) schedules contributions. The assets held by the fund determine the risk.",
        "An INR 1,000 contribution buys 50 units at INR 20 per unit and 40 units at INR 25. Unit values can also fall.",
        "Compare a monthly contribution with a single investment of the same total amount.",
        "sip sips mutual fund funds systematic investing investment units"),
    "risk": (
        "Diversification and risk",
        "Diversification spreads exposure across assets with different sources of risk. A broad market decline can still affect multiple holdings together.",
        "Owning three companies that all depend on the same supplier leaves a shared risk if the supplier stops production.",
        "Which holdings in the practice market depend on the same industry?",
        "diversification risk management portfolio stocks crypto concentration volatility"),
    "insurance": (
        "Insurance and exclusions",
        "A premium pays for specified protection. Coverage limits, exclusions and deductibles determine which costs the policyholder still bears.",
        "A policy can cover hospital stays while excluding routine consultations. A premium payment alone does not establish eligibility for a claim.",
        "Identify one excluded event in the illustrative policy.",
        "insurance policy claim premium deductible coverage exclusions"),
    "safety": (
        "Payment safety",
        "A request for payment can move money out of an account. Receiving a UPI payment does not require entering a UPI PIN. Verify unexpected requests using a trusted channel.",
        "A supposed refund opens a payment approval screen. The direction of the payment contradicts the message.",
        "How could you verify the refund without using a link from the sender?",
        "fraud upi scams scam phishing safety verification suspicious"),
}
# Each lesson ends with a short assessment. Answers and rationales stay on the server.
QUESTIONS = {
    "reserves": ("What is the most liquid resource for an immediate bill?",
                 ["Available cash", "A locked deposit", "An expected bonus"], 0,
                 "Only available cash is immediately accessible in this example."),
    "debt": ("What changes immediately when the exercise bill goes on a credit card?",
             ["Debt falls", "Debt rises and cash stays available", "The bill disappears"], 1,
             "The card creates a liability even when cash is unchanged."),
    "compound": ("What earns the second year's return if all earnings stay invested?",
                 ["Only the starting principal", "Only the first year's earnings", "Principal plus accumulated earnings"], 2,
                 "Reinvested earnings become part of the next period's base."),
    "inflation": ("Savings grow 4% while the basket rises 6%. What happens to purchasing power?",
                  ["It falls", "It rises", "It stays constant"], 0,
                  "The basket has grown more expensive faster than the savings have grown."),
    "funds": ("What does a SIP establish?", ["A minimum profit", "A contribution schedule", "A fixed sale price"], 1,
              "Scheduled contributions leave the outcome exposed to market changes."),
    "risk": ("Which portfolio has more shared industry risk?",
             ["Several unrelated sectors", "A broad basket of industries", "Three airlines"], 2,
             "All three airlines can be affected by the same fuel price shock."),
    "insurance": ("Where would you check for events outside a policy's protection?",
                  ["The exclusions", "The payment receipt", "The company logo"], 0,
                  "Exclusions specify events or costs the policy does not cover."),
    "safety": ("A stranger requests a PIN to send a refund. What is safest?",
               ["Approve the request", "Stop and verify independently", "Reply to the stranger"], 1,
               "Use a trusted app or contact channel to check the claim."),
}
FRAUD = {
    "upi": ("Cashback notification", "An unknown sender promises ₹5,000 cashback if you approve a collect request.",
            ["Approve to collect", "Reject and report the request", "Ask the sender to try again"], 1,
            "The request asks you to pay. A PIN is unnecessary for receiving the reward."),
    "qr": ("Refund at a market", "A seller asks you to scan a QR code and confirm a debit to receive a refund.",
           ["Stop and check the account independently", "Confirm the debit", "Ask for a smaller debit"], 0,
           "The debit would send money out. Check the transaction history independently."),
    "phishing": ("Account warning", "An SMS says your fictional bank account will close in ten minutes. It directs you to verify-now.invalid.",
                 ["Follow the message", "Call the number in the message", "Open the bank app independently"], 2,
                 "Urgency and an unfamiliar address are warning signs. Use a trusted channel."),
    "otp": ("Delivery message", "An unexpected delivery message asks for a banking code to cancel a fee.",
            ["Reply with the code", "Ignore the request and check the official order history", "Forward the message to a friend for approval"], 1,
            "A code can authorize an action. Verify the order through the original service."),
    "investment": ("Private investment group", "A chat promoter promises to double every deposit in a week. The offer expires in five minutes.",
                   ["Decline and check registration independently", "Make a small deposit", "Invite a friend"], 0,
                   "Guaranteed high returns and pressure to act are warning signs."),
    "token": ("Token giveaway", "A fictional exchange promises free tokens in return for a wallet recovery phrase.",
              ["Send a screenshot", "Send part of the phrase", "Reject the offer and report the sender"], 2,
              "Anyone with the recovery phrase could control the wallet. Keep it private."),
    "receipt": ("Expected UPI transfer", "You open your payment app independently. The transaction history shows the expected ₹300 credit from a friend. No action is requested.",
                ["Treat every credit as fraud", "Recognize the confirmed receipt", "Send a matching payment back"], 1,
                "The credit matches an expected transfer in your own account history. A sender's screenshot alone would not confirm it."),
    "website": ("Account review email", "An email opens a page labelled ‘Bank support’ at verify.invalid. It copies the bank logo and asks for a PIN to unlock statements.",
                ["Close the page and check via the official app", "Trust the copied logo", "Enter the PIN on that page"], 0,
                "Logos are easy to copy. Check the address and use a separate, trusted route to the bank."),
    "launch": ("Early token access", "A stranger advertises a fictional token launch through a new exchange. It promises guaranteed gains after a private activation transfer.",
               ["Transfer the activation fee", "Accept a screenshot as proof", "Decline and verify independently"], 2,
               "The upfront transfer and guaranteed gain are warning signs. A convincing exchange interface can be fabricated."),
    "pump": ("Coordinated buying", "A private group urges members to buy a thinly traded fictional token at noon, then recruit others before the organizers sell.",
             ["Buy before noon", "Recognize a possible pump and dump and decline", "Recruit new buyers"], 1,
             "Organizers can sell into the demand they create. Later participants may be left unable to sell at the promoted price."),
}
for code, (_, prompt, options, answer, explanation) in FRAUD.items():
    QUESTIONS[code] = (prompt, options, answer, explanation)


def calculate(cash, target, monthly):
    gap = max(Decimal(0), Decimal(target) - Decimal(cash))
    months = (gap / Decimal(monthly)).to_integral_value(rounding=ROUND_CEILING)
    return {"gap": amount(gap), "months": int(months)}


def catalog():
    return dict(version=VERSION, lessons=[
        dict(id=k, title=v[0], principle=v[1], example=v[2], exercise=v[3])
        for k, v in LESSONS.items()], questions=[
        dict(id=k, title=FRAUD[k][0] if k in FRAUD else LESSONS[k][0],
             fraud=k in FRAUD, prompt=v[0], options=v[1])
        for k, v in QUESTIONS.items()])
