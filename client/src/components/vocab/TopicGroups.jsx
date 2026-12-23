import { Link } from 'react-router-dom';
import { HiOutlineBookOpen, HiOutlineChevronDown } from 'react-icons/hi2';

const topicGroups = [
  { title: 'Mỹ thuật', cover: 'oil_painting', key: 'art' },
  { title: 'Thủ công mỹ nghệ', cover: 'ceramics', key: 'craft' }
];

function groupKey(topic) {
  if (topic.icon === 'HiSparkles' || ['Fine Crafts & Handicrafts', 'Fine Arts & Crafts Professions'].includes(topic.name)) return 'craft';
  return 'art';
}

export default function TopicGroups({ topics }) {
  return (
    <div className="topic-catalog">
      {topicGroups.map(({ title, cover, key }) => {
        const children = topics.filter(topic => groupKey(topic) === key);
        return (
          <details key={key} name="study-topic-group">
            <summary>
              <img src={`/images/vocab/${cover}.jpg`} alt="" className="topic-cover" />
              <span className="topic-group-title">{title}<HiOutlineChevronDown aria-hidden="true" /></span>
            </summary>
            {children.length ? (
              <ul>
                {children.map(topic => {
                  const label = key === 'craft' && topic.name_vi === title ? 'Các loại hình thủ công mỹ nghệ' : topic.name_vi || topic.name;
                  const path = `/topics/${topic.id}`;
                  return (
                    <li key={topic.id}>
                      <h3><Link to={path}>{label}</Link></h3>
                      <Link className="topic-flashcards" to={`${path}/flashcards`} aria-label={`Học bằng thẻ: ${label}`}>
                        <HiOutlineBookOpen aria-hidden="true" /> Học bằng thẻ
                      </Link>
                    </li>
                  );
                })}
              </ul>
            ) : <p className="p-5">Chưa có chủ đề con.</p>}
          </details>
        );
      })}
    </div>
  );
}
