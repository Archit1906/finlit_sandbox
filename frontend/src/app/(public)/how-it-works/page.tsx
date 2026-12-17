import Link from "next/link";
export const metadata = { title: "How it works" };
export default function Guide() {
  return (
    <article className="public-wrap reading">
      <h1>How it works</h1>
      <h2>Try a decision</h2>
      <p>
        In the <Link href="/#scenario">medical bill example</Link>, switch
        between using savings, selling investments and borrowing. Compare cash,
        holdings and new debt immediately after payment. The example excludes
        fees, taxes and future interest.
      </p>
      <h2>Choose your starting point</h2>
      <p>
        Use a local practice profile. Pick a life persona and set fictional
        finances, difficulty and goals. For independent stock or crypto
        practice, choose a market and skip the life questions.
      </p>
      <h2>Review your setup</h2>
      <p>
        Save your setup on this device. Open the{" "}
        <Link href="/dashboard">dashboard</Link> to explore the example
        household or plan a budget and goals for your life profile. Try the{" "}
        <Link href="/simulation">seven-day simulation</Link> to compare payment
        options and review your decision. In the{" "}
        <Link href="/markets">practice markets</Link>, preview virtual orders
        against synthetic quotes. Each market has separate funds.
      </p>
      <h2 id="resources">Resources</h2>
      <dl>
        <dt>Cash reserve</dt>
        <dd>Money set aside for an unexpected expense.</dd>
        <dt>Holdings</dt>
        <dd>Assets you own, such as shares or fund units.</dd>
        <dt>Principal</dt>
        <dd>The amount borrowed before interest and other charges.</dd>
      </dl>
      <Link className="action" href="/register">
        Start practising
      </Link>
    </article>
  );
}
