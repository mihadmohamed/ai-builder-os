import type { SVGProps } from "react";

type IconProps = SVGProps<SVGSVGElement>;
const base = { width: 20, height: 20, viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: 2, strokeLinecap: "round" as const, strokeLinejoin: "round" as const, "aria-hidden": true };

export const ArrowRight = (props: IconProps) => <svg {...base} {...props}><path d="M5 12h14M13 6l6 6-6 6" /></svg>;
export const ChevronRight = (props: IconProps) => <svg {...base} {...props}><path d="m9 18 6-6-6-6" /></svg>;
export const ChevronDown = (props: IconProps) => <svg {...base} {...props}><path d="m6 9 6 6 6-6" /></svg>;
export const Menu = (props: IconProps) => <svg {...base} {...props}><path d="M4 6h16M4 12h16M4 18h16" /></svg>;
export const MoreVertical = (props: IconProps) => <svg {...base} {...props}><circle cx="12" cy="5" r="1" fill="currentColor" stroke="none" /><circle cx="12" cy="12" r="1" fill="currentColor" stroke="none" /><circle cx="12" cy="19" r="1" fill="currentColor" stroke="none" /></svg>;
export const Search = (props: IconProps) => <svg {...base} {...props}><circle cx="11" cy="11" r="7" /><path d="m20 20-4-4" /></svg>;
export const Check = (props: IconProps) => <svg {...base} {...props}><path d="m5 12 4 4L19 6" /></svg>;
export const X = (props: IconProps) => <svg {...base} {...props}><path d="M6 6l12 12M18 6 6 18" /></svg>;
export const Minus = (props: IconProps) => <svg {...base} {...props}><path d="M6 12h12" /></svg>;
export const Alert = (props: IconProps) => <svg {...base} {...props}><path d="M12 3 2.8 20h18.4L12 3Z" /><path d="M12 9v4M12 17h.01" /></svg>;
export const Info = (props: IconProps) => <svg {...base} {...props}><circle cx="12" cy="12" r="9" /><path d="M12 11v6M12 7h.01" /></svg>;
export const Back = (props: IconProps) => <svg {...base} {...props}><path d="m15 18-6-6 6-6" /></svg>;
export const External = (props: IconProps) => <svg {...base} {...props}><path d="M14 4h6v6M20 4l-9 9" /><path d="M18 13v6H5V6h6" /></svg>;
