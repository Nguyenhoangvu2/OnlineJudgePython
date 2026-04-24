// frontend/src/components/ProblemCard/ProblemCardSkeleton.tsx

import React from 'react';
import { Card, Placeholder } from 'react-bootstrap';

interface ProblemCardSkeletonProps {
  /** Số lượng dòng trong skeleton */
  lines?: number;
  /** Có hiển thị stats không */
  showStats?: boolean;
  /** Có hiển thị tags không */
  showTags?: boolean;
}

export const ProblemCardSkeleton: React.FC<ProblemCardSkeletonProps> = ({
  lines = 2,
  showStats = true,
  showTags = true,
}) => {
  return (
    <Card 
      className="h-100 shadow-sm" 
      aria-label="Đang tải bài tập"  // ✅ THÊM: accessibility
    >
      <Card.Body>
        {/* Title placeholder */}
        <Placeholder as={Card.Title} animation="glow">
          <Placeholder xs={8} />
        </Placeholder>
        
        {/* Difficulty badge placeholder */}
        <div className="mb-3">
          <Placeholder as="div" animation="glow">
            <Placeholder xs={4} className="me-2" />
          </Placeholder>
        </div>

        {/* Stats placeholders */}
        {showStats && (
          <div className="mb-3">
            <Placeholder as={Card.Text} animation="glow">
              <Placeholder xs={12} className="mb-2" />
              {Array.from({ length: lines }).map((_, idx) => (
                <Placeholder key={idx} xs={6} className="mb-1" />
              ))}
            </Placeholder>
          </div>
        )}

        {/* Tags placeholders */}
        {showTags && (
          <div className="mb-3">
            <Placeholder as="div" animation="glow">
              <Placeholder xs={3} className="me-1" />
              <Placeholder xs={4} className="me-1" />
              <Placeholder xs={2} />
            </Placeholder>
          </div>
        )}

        {/* Button placeholder */}
        <Placeholder as="div" animation="glow">
          <Placeholder.Button 
            variant="primary" 
            xs={12} 
            disabled  // ✅ THÊM: disabled để tránh click
          />
        </Placeholder>
      </Card.Body>
    </Card>
  );
};

export default ProblemCardSkeleton;