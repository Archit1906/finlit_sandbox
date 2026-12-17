// Display only. The server supplies settled, quantized decimal strings.
const groups = new Intl.NumberFormat("en-IN");
function parts(decimal: string) {
  const match = /^([+-]?)(\d+)(?:\.(\d+))?$/.exec(decimal);
  if (!match) throw new RangeError("Expected a decimal string");
  const [, sign, integer, fraction = ""] = match;
  return {
    sign,
    integer: groups.format(BigInt(integer)),
    fraction,
    zero: !/[1-9]/.test(decimal),
  };
}
export function formatINR(amount: string) {
  const { sign, integer, fraction } = parts(amount);
  if (fraction.length > 2)
    throw new RangeError("Expected an INR amount quantized to paise");
  return `${sign === "-" ? "−" : ""}₹${integer}.${fraction.padEnd(2, "0")}`;
}
export function formatChange(percent: string) {
  const { sign, integer, fraction, zero } = parts(percent);
  return `${zero ? "" : sign === "-" ? "−" : "+"}${integer}${fraction ? `.${fraction}` : ""}%`;
}
