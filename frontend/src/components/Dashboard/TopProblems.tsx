// frontend/src/components/Dashboard/TopProblems.tsx

import React from 'react';
import { Card, Table, Badge } from 'react-bootstrap';
import { Link } from 'react-router-dom';
import { getDifficultyDisplay } from '../../utils/formatters';

interface TopProblem {
  problem_id: number;
  title: string;
  difficulty: string;
  acceptance_rate: number;
  submission_count: number;
}

interface TopProblemsProps {
  problems: TopProblem[];
  title?: string;
  loading?: boolean;
}

export const TopProblems: React.FC<TopProblemsProps> = ({
  problems,
  title = 'Bài tập nổi bật',
  loading = false,
}) => {
  // Hiển thị trạng thái loading
  if (loading) {
    return (
      <Card className="shadow-sm h-100">
        <Card.Header className="bg-white border-bottom">
          <h6 className="mb-0 fw-semibold">{title}</h6>
        </Card.Header>
        <Card.Body>
          <div className="text-center py-4">
            <div className="spinner-border text-primary" role="status">
              <span className="visually-hidden">Đang tải...</span>
            </div>
          </div>
        </Card.Body>
      </Card>
    );
  }

  // Hiển thị thông báo khi không có dữ liệu
  if (problems.length === 0) {
    return (
      <Card className="shadow-sm h-100">
        <Card.Header className="bg-white border-bottom">
          <h6 className="mb-0 fw-semibold">{title}</h6>
        </Card.Header>
        <Card.Body>
          <div className="text-center py-4 text-muted">
            <p className="mb-0">Không có dữ liệu bài tập</p>
          </div>
        </Card.Body>
      </Card>
    );
  }

  return (
    <Card className="shadow-sm h-100">
      <Card.Header className="bg-white border-bottom d-flex justify-content-between align-items-center">
        <h6 className="mb-0 fw-semibold">{title}</h6>
        <Link to="/problems" className="text-primary small">
          Xem tất cả
        </Link>
      </Card.Header>
      <Card.Body className="p-0">
        <div className="table-responsive">
          <Table hover className="mb-0">
            <thead className="table-light">
              <tr>
                <th>#</th>
                <th>Bài tập</th>
                <th>Độ khó</th>
                <th>Tỷ lệ chấp nhận</th>
                <th>Lượt nộp</th>
              </tr>
            </thead>
            <tbody>
              {problems.map((problem, index) => {
                const difficulty = getDifficultyDisplay(problem.difficulty);
                return (
                  <tr key={problem.problem_id}>
                    <td className="text-muted">{index + 1}</td>
                    <td>
                      <Link to={`/problems/${problem.problem_id}`} className="text-decoration-none">
                        {problem.title}
                      </Link>
                    </td>
                    <td>
                      <Badge bg={difficulty.color} pill>
                        {difficulty.label}
                      </Badge>
                    </td>
                    <td className="fw-semibold">{problem.acceptance_rate.toFixed(1)}%</td>
                    <td className="text-muted">{problem.submission_count.toLocaleString()}</td>
                  </tr>
                );
              })}
            </tbody>
          </Table>
        </div>
      </Card.Body>
    </Card>
  );
};

export default TopProblems;