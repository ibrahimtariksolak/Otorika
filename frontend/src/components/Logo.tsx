/**
 * Otorika logosu, satır içi SVG.
 *
 * Kaynak dosyalar docs/brand/ ve public/brand/ altında. Burada satır içi
 * çünkü mürekkep kısmı `currentColor`: aynı bileşen açık zeminde siyah,
 * koyu zeminde (ör. yazdırma dışı bir koyu bant) beyaz çizilebilir.
 * Kehribar (#E9A23B) sabittir -- logonun kimliği o iki işarette.
 */
export function Wordmark({
  className,
  title = "Otorika",
}: {
  className?: string;
  title?: string;
}) {
  return (
    <svg
      viewBox="0 0 810 100"
      role="img"
      aria-label={title}
      className={className}
      xmlns="http://www.w3.org/2000/svg"
    >
      <defs>
        <clipPath id="otk-band">
          <rect x="0" y="0" width="810" height="100" />
        </clipPath>
        <mask id="otk-obar" maskUnits="userSpaceOnUse" x="0" y="0" width="130" height="100">
          <rect x="0" y="0" width="130" height="100" fill="#fff" />
          <rect x="-1" y="40" width="132" height="20" fill="#000" />
        </mask>
      </defs>
      <g fill="none" stroke="currentColor" strokeWidth="23" clipPath="url(#otk-band)">
        <rect x="11.5" y="11" width="99" height="78" rx="24" mask="url(#otk-obar)" />
        <path d="M137 11H251M194 0V100" />
        <rect x="271.5" y="11" width="97" height="78" rx="24" />
        <path d="M420 100V11H488a22 22 0 0 1 0 44H420M474 55L514 100" />
        <path d="M562 0V100" />
        <g transform="translate(-35 0)">
          <path d="M646 0V100M656 54L708 -2M670 44L716 102" />
          <path d="M722 104L764 11H800L842 104" strokeLinejoin="round" />
        </g>
      </g>
      <rect x="0" y="47" width="122" height="6" fill="#E9A23B" />
      <path d="M747 64L768 100H726Z" fill="#E9A23B" />
    </svg>
  );
}
