// frontend/src/components/Users/UserStatsCard.tsx

import React from 'react';
import { Card, Row, Col, ProgressBar } from 'react-bootstrap';
import { FaCode, FaCheckCircle, FaChartLine, FaExclamationTriangle } from 'react-icons/fa';
import { UserStatistics } from '../../types/user';
import { formatNumber } from '../../utils/formatters';

interface UserStatsCardProps {
  stats: UserStatistics;
}

export const UserStatsCard: React.FC<UserStatsCardProps> = ({ stats }) => {
  // Lấy màu sắc theo mức độ rủi ro
  const getRiskColor = (level: string) => {
    switch (level) {
      case 'HIGH': return 'danger';
      case 'MEDIUM': return 'warning';
      case 'LOW': return 'info';
      default: return 'success';
    }
  };

  const acceptanceRate = stats.acceptance_rate || 0;
  const riskLevel = stats.plagiarism.risk_level;

  return (
    <Card className="shadow-sm">
      <Card.Body>
        <Row>
          <Col md={3}>
            <div className="text-center p-3">
              <FaCode size={32} className="text-primary mb-2" />
              <h3>{formatNumber(stats.total_submissions)}</h3>
              <div className="text-muted small">Tổng số bài nộp</div>
            </div>
          </Col>
          <Col md={3}>
            <div className="text-center p-3">
              <FaCheckCircle size={32} className="text-success mb-2" />
              <h3>{formatNumber(stats.accepted_submissions)}</h3>
              <div className="text-muted small">Đã chấp nhận</div>
            </div>
          </Col>
          <Col md={3}>
            <div className="text-center p-3">
              <FaChartLine size={32} className="text-info mb-2" />
              <h3>{stats.solved_problems}</h3>
              <div className="text-muted small">Bài đã giải</div>
            </div>
          </Col>
          <Col md={3}>
            <div className="text-center p-3">
              <FaExclamationTriangle size={32} className={`text-${getRiskColor(riskLevel)} mb-2`} />
              <h3>{stats.plagiarism.flagged_submissions}</h3>
              <div className="text-muted small">Cảnh báo đạo văn</div>
            </div>
          </Col>
        </Row>

        <div className="mt-3">
          <div className="d-flex justify-content-between mb-1">
            <small>Tỷ lệ chấp nhận</small>
            <small className="text-success">{acceptanceRate.toFixed(1)}%</small>
          </div>
          <ProgressBar
            now={acceptanceRate}
            variant="success"
            style={{ height: '8px' }}
          />
        </div>

        <div className="mt-3">
          <div className="d-flex justify-content-between mb-1">
            <small>Mức độ rủi ro đạo văn</small>
            <small className={`text-${getRiskColor(riskLevel)}`}>
              {riskLevel === 'HIGH' ? 'CAO' :
               riskLevel === 'MEDIUM' ? 'TRUNG BÌNH' :
               riskLevel === 'LOW' ? 'THẤP' : 'KHÔNG'}
            </small>
          </div>
          <ProgressBar
            now={stats.plagiarism.average_similarity_score * 100}
            variant={getRiskColor(riskLevel)}
            style={{ height: '8px' }}
          />
        </div>

        {stats.plagiarism.most_plagiarized_submission && (
          <div className="mt-3 text-muted small">
            Bài nộp bị đạo văn nhiều nhất: {stats.plagiarism.most_plagiarized_submission.similarity_score}%
          </div>
        )}
      </Card.Body>
    </Card>
  );
};

export default UserStatsCard;