// frontend/src/components/ProblemCard/ProblemCardList.tsx

import React from 'react';
import { Row, Col } from 'react-bootstrap';
import { ProblemCard } from './ProblemCard';
import { ProblemCardSkeleton } from './ProblemCardSkeleton';
import { ProblemResponse } from '../../api/problems';

interface ProblemCardListProps {
  problems: ProblemResponse[];
  loading?: boolean;
  skeletonCount?: number;
  showStats?: boolean;
  showTags?: boolean;
  compact?: boolean;
  onProblemClick?: (problemId: number) => void;
}

export const ProblemCardList: React.FC<ProblemCardListProps> = ({
  problems,
  loading = false,
  skeletonCount = 6,
  showStats = true,
  showTags = true,
  compact = false,
  onProblemClick,
}) => {
  // Hiển thị skeleton khi đang tải
  if (loading) {
    return (
      <Row xs={1} md={2} lg={3} className="g-4">
        {Array.from({ length: skeletonCount }).map((_, index) => (
          <Col key={index}>
            <ProblemCardSkeleton />
          </Col>
        ))}
      </Row>
    );
  }

  // Hiển thị thông báo khi không có bài tập nào
  if (problems.length === 0) {
    return (
      <div className="text-center py-5">
        <h5 className="text-muted">Không tìm thấy bài tập</h5>
        <p className="text-muted">Hãy thử điều chỉnh tìm kiếm hoặc bộ lọc của bạn</p>
      </div>
    );
  }

  // Hiển thị danh sách bài tập
  return (
    <Row xs={1} md={2} lg={3} className="g-4">
      {problems.map((problem) => (
        <Col key={problem.id}>
          <ProblemCard
            id={problem.id}
            title={problem.title}
            difficulty={problem.difficulty as 'easy' | 'medium' | 'hard'}
            acceptanceRate={problem.acceptance_rate}
            totalSubmissions={problem.total_submissions}
            solvedCount={problem.solved_count}
            tags={problem.tags_list}
            timeLimit={problem.time_limit}
            memoryLimit={problem.memory_limit}
            cpuLimit={(problem as any).cpu_limit}  // ✅ THÊM (khi backend có)
            isPublic={problem.is_public}
            createdAt={problem.created_at}
            showStats={showStats}
            showTags={showTags}
            compact={compact}
            onClick={() => onProblemClick?.(problem.id)}
          />
        </Col>
      ))}
    </Row>
  );
};

export default ProblemCardList;