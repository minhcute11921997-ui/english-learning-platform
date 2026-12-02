import { useState } from 'react';
import { Link } from 'react-router-dom';
import { FiArrowDown, FiArrowRight, FiCamera, FiCheckSquare, FiClock, FiImage } from 'react-icons/fi';
import Brand from '../components/layout/Brand';
import CraftCover from '../components/layout/CraftCover';
import DongHoPrint from '../components/layout/DongHoPrint';
import './welcome.css';

const sampleWords = [
  {
    category: 'Gốm sứ',
    word: 'ceramics',
    meaning: 'nghệ thuật gốm sứ',
    image: '/images/vietnamese-peony-plate.webp',
    alt: 'Đĩa gốm Việt Nam trang trí hoa mẫu đơn màu lam',
    hint: 'Quan sát họa tiết màu lam dưới lớp men. Thuật ngữ tiếng Anh nào chỉ nghệ thuật gốm sứ?',
    example: 'This plate is an example of Vietnamese ceramics.',
    translation: 'Chiếc đĩa này là một ví dụ về gốm sứ Việt Nam.',
    source: 'https://www.metmuseum.org/art/collection/search/37451'
  },
  {
    category: 'Sơn mài',
    word: 'lacquerware',
    meaning: 'đồ sơn mài mỹ nghệ',
    image: '/images/vocab/lacquerware.jpg',
    alt: 'Hộp sơn mài tròn màu đỏ nâu có hoa văn vàng',
    hint: 'Quan sát lớp phủ bóng và hoa văn của chiếc hộp. Thuật ngữ tiếng Anh nào chỉ đồ sơn mài?',
    example: 'This lacquerware box has a glossy finish.',
    translation: 'Chiếc hộp sơn mài này có bề mặt bóng.'
  },
  {
    category: 'Thêu tay',
    word: 'embroidery',
    meaning: 'kỹ thuật thêu, đồ thêu',
    image: '/images/vocab/embroidery.jpg',
    alt: 'Túi vải đen có họa tiết hoa thêu bằng chỉ màu',
    hint: 'Quan sát họa tiết hoa được tạo bằng chỉ trên nền vải. Kỹ thuật này có tên tiếng Anh là gì?',
    example: 'The bag is decorated with floral embroidery.',
    translation: 'Chiếc túi được trang trí bằng họa tiết hoa thêu.'
  }
];

const learningFeatures = [
  { icon: FiImage, name: 'Thẻ từ minh họa', description: 'Học thuật ngữ qua ảnh hiện vật, nghĩa tiếng Việt và câu ví dụ song ngữ.' },
  { icon: FiCheckSquare, name: 'Bài tập theo chủ đề', description: 'Nhận diện thuật ngữ qua ảnh, chọn nghĩa phù hợp và điền từ vào câu.' },
  { icon: FiClock, name: 'Sổ từ và lịch ôn tập', description: 'Lưu từ vào sổ cá nhân. Lịch ôn được điều chỉnh theo mức độ ghi nhớ bạn tự đánh giá.' },
  { icon: FiCamera, name: 'Tra từ qua ảnh', description: 'Tải ảnh lên để hệ thống gợi ý thuật ngữ phù hợp trong phạm vi kho từ.' }
];

export default function WelcomePage() {
  const [sample, setSample] = useState(sampleWords[0]);
  const [showAnswer, setShowAnswer] = useState(false);

  function chooseSample(word) {
    setSample(word);
    setShowAnswer(false);
  }

  return (
    <div className="welcome">
      <a className="studio-skip-link" href="#welcome-main">Đến nội dung chính</a>
      <header className="welcome-header">
        <div className="welcome-container welcome-header-inner">
          <div className="welcome-identity">
            <Brand />
            <div className="welcome-creator">
              <span>Người tạo web</span>
              <strong>Nguyễn Đức Phúc</strong>
            </div>
          </div>
          <nav aria-label="Điều hướng trang giới thiệu">
            <a href="#hoc-thu" className="welcome-nav-link">Học thử</a>
            <a href="#cach-hoc" className="welcome-nav-link">Cách học</a>
            <Link to="/login" className="btn btn-secondary">Đăng nhập</Link>
          </nav>
        </div>
      </header>

      <main id="welcome-main">
        <section className="welcome-hero" aria-labelledby="welcome-title">
          <div className="welcome-container welcome-hero-inner">
            <div className="welcome-copy">
              <h1 id="welcome-title">Từ vựng tiếng Anh <span>về thủ công mỹ nghệ</span></h1>
              <p>
                Tìm hiểu thuật ngữ về vật liệu, kỹ thuật chế tác và sản phẩm thủ công
                qua hình ảnh, nghĩa tiếng Việt và câu ví dụ song ngữ.
              </p>
              <div className="welcome-actions">
                <a href="#hoc-thu" className="btn btn-primary">Xem thẻ từ mẫu <FiArrowDown aria-hidden="true" /></a>
                <Link to="/register" className="btn btn-secondary">Tạo tài khoản</Link>
              </div>
            </div>
            <CraftCover className="welcome-cover" />
          </div>
        </section>

        <section className="welcome-container welcome-lesson" id="hoc-thu" aria-labelledby="welcome-lesson-title">
          <div className="welcome-lesson-copy">
            <h2 id="welcome-lesson-title">Học thử theo chủ đề</h2>
            <p>Chọn một nhóm từ, quan sát ảnh và trả lời câu hỏi. Mở đáp án để đối chiếu thuật ngữ, nghĩa và câu ví dụ.</p>
            <div className="welcome-sample-options" role="group" aria-label="Chọn thẻ từ học thử">
              {sampleWords.map((word) => (
                <button
                  key={word.word}
                  type="button"
                  aria-pressed={sample === word}
                  onClick={() => chooseSample(word)}
                >
                  {word.category}
                </button>
              ))}
            </div>
          </div>
          <article className="welcome-card" aria-label="Thẻ từ học thử">
            <figure className="welcome-card-media">
              <img src={sample.image} alt={sample.alt} loading="lazy" />
              {sample.source && (
                <figcaption><a href={sample.source} target="_blank" rel="noreferrer">Đĩa hoa mẫu đơn · The Met</a></figcaption>
              )}
            </figure>
            <div className="welcome-card-copy">
              <div className="welcome-card-text" aria-live="polite">
                {showAnswer ? (
                  <>
                    <h3 lang="en">{sample.word}</h3>
                    <p className="welcome-card-meaning">{sample.meaning}</p>
                    <p className="welcome-card-example" lang="en">{sample.example}</p>
                    <p>{sample.translation}</p>
                  </>
                ) : (
                  <>
                    <h3>{sample.category}</h3>
                    <p>{sample.hint}</p>
                  </>
                )}
              </div>
              <button className="btn btn-primary" type="button" onClick={() => setShowAnswer((visible) => !visible)}>
                {showAnswer ? 'Ẩn đáp án' : 'Xem đáp án'}
              </button>
            </div>
          </article>
        </section>

        <section className="welcome-learning" id="cach-hoc" aria-labelledby="welcome-learning-title">
          <div className="welcome-container">
            <h2 id="welcome-learning-title">Cách học trên EngLearn.art</h2>
            <p>Học với ảnh tác phẩm và hiện vật thuộc hai mảng Mỹ thuật và Thủ công mỹ nghệ.</p>
            <ul className="welcome-feature-list">
              {learningFeatures.map(({ icon: Icon, name, description }) => (
                <li key={name}>
                  <Icon aria-hidden="true" />
                  <h3>{name}</h3>
                  <p>{description}</p>
                </li>
              ))}
            </ul>
          </div>
        </section>

        <section className="welcome-container welcome-story" aria-labelledby="welcome-story-title">
          <DongHoPrint className="welcome-woodcut" />
          <div className="welcome-story-copy">
            <h2 id="welcome-story-title">Nghề in khắc gỗ Đông Hồ</h2>
            <p>
              Quy trình làm tranh Đông Hồ gồm vẽ mẫu, khắc ván, chuẩn bị màu và in lên giấy.
              Bản in <cite>Đám cưới chuột</cite> minh họa thành phẩm và giúp người học liên hệ
              thuật ngữ với dụng cụ, thao tác và sản phẩm của nghề.
            </p>
            <dl>
              <div><dt lang="en">woodblock</dt><dd>ván in gỗ</dd></div>
              <div><dt lang="en">carve</dt><dd>khắc</dd></div>
              <div><dt lang="en">woodblock print</dt><dd>bản in khắc gỗ</dd></div>
            </dl>
          </div>
        </section>

        <section className="welcome-container welcome-start" aria-labelledby="welcome-start-title">
          <div>
            <h2 id="welcome-start-title">Bắt đầu học trên EngLearn.art</h2>
            <p>Tạo tài khoản để lưu từ vựng, làm bài tập và theo dõi lịch ôn tập.</p>
          </div>
          <div className="welcome-actions">
            <Link to="/register" className="btn btn-primary">Tạo tài khoản <FiArrowRight aria-hidden="true" /></Link>
            <Link to="/login" className="btn btn-secondary">Đăng nhập</Link>
          </div>
        </section>
      </main>

      <footer className="welcome-container welcome-footer">
        <span>EngLearn.art</span>
      </footer>
    </div>
  );
}
