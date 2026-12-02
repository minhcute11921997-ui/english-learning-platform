export default function CraftCover({ className }) {
  return (
    <figure className={className}>
      {/* Bản WebP được chuyển định dạng và thu nhỏ từ ảnh nguồn. */}
      <img
        src="/images/bat-trang-pottery.webp"
        alt="Người thợ cầm cọ trang trí đồ gốm tại làng Bát Tràng"
        width={1440}
        height={1080}
        fetchPriority="high"
      />
      <figcaption>
        <span>Công đoạn trang trí gốm tại làng nghề Bát Tràng</span>
        <small>
          <a href="https://commons.wikimedia.org/wiki/File:Bat-Trang-Ceramic-Village6.jpg" target="_blank" rel="noreferrer">
            Ảnh của Steven C. Price
          </a>
          {' · '}
          <a href="https://creativecommons.org/licenses/by-sa/4.0/" target="_blank" rel="noreferrer">CC BY-SA 4.0</a>
        </small>
      </figcaption>
    </figure>
  );
}
