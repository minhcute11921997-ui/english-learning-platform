export default function DongHoPrint({ className }) {
  return (
    <figure className={className}>
      <img
        src="/images/dong-ho-dam-cuoi-chuot.webp"
        alt="Tranh Đám cưới chuột với cảnh dâng lễ vật cho mèo và đoàn rước dâu"
        width={1440}
        height={1088}
        loading="lazy"
      />
      <figcaption>
        <a
          href="https://commons.wikimedia.org/wiki/File:%C4%90%C3%A1m_c%C6%B0%E1%BB%9Bi_chu%E1%BB%99t.JPG"
          target="_blank"
          rel="noreferrer"
        >
          Đám cưới chuột
        </a>
        <span>Thành phẩm của nghề in khắc gỗ Đông Hồ</span>
      </figcaption>
    </figure>
  );
}
