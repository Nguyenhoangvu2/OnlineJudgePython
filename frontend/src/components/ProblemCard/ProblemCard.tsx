// frontend/src/components/ProblemCard/ProblemCard.tsx

import React from 'react';
import { Card, Badge, Button, Row, Col } from 'react-bootstrap';
import { Link as RouterLink } from 'react-router-dom';
import { 
  FaCheckCircle, 
  FaTimesCircle, 
  FaChartLine, 
  FaCode, 
  FaClock, 
  FaMemory,
  FaMicrochip
} from 'react-icons/fa';
import { formatNumber, getDifficultyDisplay, formatRelativeTime } from '../../utils/formatters';

interface ProblemCardProps {
  id: number;
  title: string;
  difficulty: 'easy' | 'medium' | 'hard';
  acceptanceRate: number;
  totalSubmissions: number;
  solvedCount?: number;
  tags?: string[];
  timeLimit?: number;
  memoryLimit?: number;
  cpuLimit?: number;
  isSolved?: boolean;
  isPublic?: boolean;
  createdAt?: string;
  onClick?: () => void;
  showStats?: boolean;
  showTags?: boolean;
  compact?: boolean;
}

export const ProblemCard: React.FC<ProblemCardProps> = ({
  id,
  title,
  difficulty,
  acceptanceRate,
  totalSubmissions,
  solvedCount,
  tags = [],
  timeLimit,
  memoryLimit,
  cpuLimit,
  isSolved = false,
  isPublic = true,
  createdAt,
  onClick,
  showStats = true,
  showTags = true,
  compact = false,
}) => {
  const difficultyInfo = getDifficultyDisplay(difficulty);

  const handleClick = () => {
    if (onClick) {
      onClick();
    }
  };

  // Chế độ hiển thị thu gọn
  if (compact) {
    return (
      <Card 
        className={`problem-card mb-2 ${isSolved ? 'border-success' : ''}`}
        style={{ cursor: onClick ? 'pointer' : 'default' }}
        onClick={handleClick}
      >
        <Card.Body className="py-2">
          <Row className="align-items-center">
            <Col xs="auto">
              {isSolved ? (
                <FaCheckCircle className="text-success" size={18} />
              ) : (
                <FaCode className="text-secondary" size={18} />
              )}
            </Col>
            <Col>
              <div className="d-flex align-items-center gap-2 flex-wrap">
                <span className="fw-bold">{title}</span>
                <Badge bg={difficultyInfo.color} className="px-2 py-1">
                  {difficultyInfo.label}
                </Badge>
                {!isPublic && (
                  <Badge bg="secondary" className="px-2 py-1">
                    Riêng tư
                  </Badge>
                )}
              </div>
            </Col>
            <Col xs="auto">
              <small className="text-muted">
                {acceptanceRate?.toFixed(1) || 0}%
              </small>
            </Col>
          </Row>
        </Card.Body>
      </Card>
    );
  }

  return (
    <Card 
      className={`problem-card h-100 shadow-sm hover-shadow transition-all ${isSolved ? 'border-success' : ''}`}
      style={{ cursor: onClick ? 'pointer' : 'default' }}
      onClick={handleClick}
    >
      <Card.Body>
        {/* Header */}
        <div className="d-flex justify-content-between align-items-start mb-2">
          <div className="d-flex align-items-center gap-2 flex-wrap">
            <h5 className="mb-0">{title}</h5>
            {!isPublic && (
              <Badge bg="secondary" className="px-2 py-1">
                Riêng tư
              </Badge>
            )}
          </div>
          {isSolved && (
            <FaCheckCircle className="text-success" size={24} title="Đã giải" />
          )}
        </div>

        {/* Badge độ khó */}
        <div className="mb-3">
          <Badge 
            bg={difficultyInfo.color} 
            className="px-3 py-2"
            style={{ fontSize: '0.85rem' }}
          >
            <span className="me-1">{difficultyInfo.icon}</span>
            {difficultyInfo.label}
          </Badge>
        </div>

        {/* Thống kê */}
        {showStats && (
          <Row className="g-3 mb-3">
            <Col xs={6}>
              <div className="text-center">
                <div className="text-muted small">Tỷ lệ chấp nhận</div>
                <div className="fw-bold text-success">
                  {acceptanceRate?.toFixed(1) || 0}%
                </div>
              </div>
            </Col>
            <Col xs={6}>
              <div className="text-center">
                <div className="text-muted small">Lượt nộp</div>
                <div className="fw-bold">
                  {formatNumber(totalSubmissions || 0)}
                </div>
              </div>
            </Col>
            {solvedCount !== undefined && (
              <Col xs={6}>
                <div className="text-center">
                  <div className="text-muted small">Đã giải</div>
                  <div className="fw-bold text-primary">
                    {formatNumber(solvedCount)}
                  </div>
                </div>
              </Col>
            )}
            {timeLimit !== undefined && (
              <Col xs={6}>
                <div className="text-center">
                  <FaClock className="text-muted me-1" />
                  <span className="small">{timeLimit}s</span>
                </div>
              </Col>
            )}
            {memoryLimit !== undefined && (
              <Col xs={6}>
                <div className="text-center">
                  <FaMemory className="text-muted me-1" />
                  <span className="small">{memoryLimit} MB</span>
                </div>
              </Col>
            )}
            {cpuLimit !== undefined && (
              <Col xs={6}>
                <div className="text-center">
                  <FaMicrochip className="text-muted me-1" />
                  <span className="small">{cpuLimit} cores</span>
                </div>
              </Col>
            )}
          </Row>
        )}

        {/* Thẻ tags */}
        {showTags && tags.length > 0 && (
          <div className="mb-3">
            {tags.slice(0, 5).map((tag, index) => (
              <Badge
                key={index}
                bg="light"
                text="dark"
                className="me-1 mb-1 px-2 py-1"
                style={{ fontSize: '0.7rem' }}
              >
                {tag}
              </Badge>
            ))}
            {tags.length > 5 && (
              <Badge bg="light" text="dark" className="px-2 py-1">
                +{tags.length - 5}
              </Badge>
            )}
          </div>
        )}

        {/* Ngày tạo */}
        {createdAt && (
          <div className="text-muted small mb-3">
            <FaChartLine className="me-1" />
            Được tạo {formatRelativeTime(createdAt)}
          </div>
        )}
      </Card.Body>

      <Card.Footer className="bg-transparent border-top-0 pb-3">
        <Button
          variant={isSolved ? 'outline-success' : 'primary'}
          className="w-100"
          as={RouterLink as any}  // ✅ SỬA: thêm as any
          to={`/problems/${id}`}
          onClick={(e) => e.stopPropagation()}
        >
          {isSolved ? 'Giải lại' : 'Giải bài tập'}
          {!isSolved && <FaCode className="ms-2" />}
        </Button>
      </Card.Footer>

      <style>{`
        .problem-card {
          transition: all 0.2s ease-in-out;
          border-radius: 12px;
          overflow: hidden;
        }
        .problem-card:hover {
          transform: translateY(-4px);
          box-shadow: 0 8px 20px rgba(0, 0, 0, 0.15) !important;
        }
        .transition-all {
          transition: all 0.2s ease-in-out;
        }
      `}</style>
    </Card>
  );
};

export default ProblemCard;