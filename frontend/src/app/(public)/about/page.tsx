import Link from "next/link";
export const metadata = { title: "About" };
export default function About() {
  return (
    <article className="public-wrap reading">
      <h1>About FinLit Sandbox</h1>
      <p>
        FinLit Sandbox gives students and first-time earners a place to practise
        everyday financial decisions in an Indian context. The same ₹40,000
        expense can mean a smaller cash reserve, fewer investments or a new
        debt.
      </p>
      <h2>What you can try today</h2>
      <p>
        Compare the choices in the{" "}
        <Link href="/#scenario">medical bill example</Link>, set up a fictional
        profile and try a week in the{" "}
        <Link href="/simulation">Life Simulator</Link>. Practise with synthetic
        <Link href="/markets/stocks"> stock quotes</Link> or a{" "}
        <Link href="/markets/crypto">virtual crypto wallet</Link>.
      </p>
      <h2 id="privacy">Privacy</h2>
      <p>
        Practice profiles and plans are saved in this browser. The planning
        service receives fictional amounts, category labels and goal details to
        calculate summaries. It does not save them. Anyone using the same
        browser can open them. Use a nickname and fictional amounts. Keep
        passwords, bank details and personal identifiers out of the sandbox.
      </p>
      <p>
        Delete individual profiles under{" "}
        <Link href="/login">Practice profiles</Link>. Clearing site data also
        removes profiles and your theme preference. The simulator separately
        saves run names, opening balances and actions on the server. A 30-day
        guest cookie grants access in this browser. Clearing it loses access
        without deleting the server records. A separate 30-day cookie opens the
        stock and crypto practice accounts shared by this browser. The server
        keeps their orders and journal history after reset. Use fictional notes.
      </p>
      <h2 id="terms">Terms of use</h2>
      <p>
        Use the sandbox for education with fictional data. The examples simplify
        costs and timing. They offer no personal investment advice or guarantee
        of future results. The sandbox accepts no deposits and places no real
        orders.
      </p>
    </article>
  );
}
