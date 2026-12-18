import { denyStaffAccess } from "@/features/workspace/access";
export function GET() {
  return denyStaffAccess("Administration");
}
