// frontend/src/components/Common/Pagination.tsx

import React from 'react';
import { Pagination as BSPagination } from 'react-bootstrap';

interface PaginationProps {
  currentPage: number;
  totalPages: number;
  onPageChange: (page: number) => void;
  siblingCount?: number;
  showFirstLast?: boolean;
}

export const Pagination: React.FC<PaginationProps> = ({
  currentPage,
  totalPages,
  onPageChange,
  siblingCount = 1,
  showFirstLast = true,
}) => {
  // Lấy danh sách các số trang cần hiển thị
  const getPageNumbers = () => {
    const totalPageNumbers = siblingCount * 2 + 5;
    const pages: (number | string)[] = [];

    if (totalPages <= totalPageNumbers) {
      // Hiển thị tất cả các trang nếu tổng số trang ít
      for (let i = 1; i <= totalPages; i++) {
        pages.push(i);
      }
    } else {
      const leftSiblingIndex = Math.max(currentPage - siblingCount, 1);
      const rightSiblingIndex = Math.min(currentPage + siblingCount, totalPages);
      const showLeftDots = leftSiblingIndex > 2;
      const showRightDots = rightSiblingIndex < totalPages - 1;

      // Xử lý các trường hợp hiển thị dấu ba chấm
      if (!showLeftDots && showRightDots) {
        // Chỉ có dấu ba chấm bên phải
        for (let i = 1; i <= 3 + siblingCount * 2; i++) {
          pages.push(i);
        }
        pages.push('...');
        pages.push(totalPages);
      } else if (showLeftDots && !showRightDots) {
        // Chỉ có dấu ba chấm bên trái
        pages.push(1);
        pages.push('...');
        for (let i = totalPages - (3 + siblingCount * 2) + 1; i <= totalPages; i++) {
          pages.push(i);
        }
      } else if (showLeftDots && showRightDots) {
        // Có cả hai dấu ba chấm
        pages.push(1);
        pages.push('...');
        for (let i = leftSiblingIndex; i <= rightSiblingIndex; i++) {
          pages.push(i);
        }
        pages.push('...');
        pages.push(totalPages);
      }
    }
    return pages;
  };

  // Không hiển thị phân trang nếu chỉ có 1 trang hoặc ít hơn
  if (totalPages <= 1) return null;

  return (
    <BSPagination className="justify-content-center mt-4">
      {showFirstLast && (
        <BSPagination.First
          onClick={() => onPageChange(1)}
          disabled={currentPage === 1}
        />
      )}
      <BSPagination.Prev
        onClick={() => onPageChange(currentPage - 1)}
        disabled={currentPage === 1}
      />
      
      {getPageNumbers().map((page, index) => (
        typeof page === 'number' ? (
          <BSPagination.Item
            key={index}
            active={page === currentPage}
            onClick={() => onPageChange(page)}
          >
            {page}
          </BSPagination.Item>
        ) : (
          <BSPagination.Ellipsis key={index} disabled />
        )
      ))}
      
      <BSPagination.Next
        onClick={() => onPageChange(currentPage + 1)}
        disabled={currentPage === totalPages}
      />
      {showFirstLast && (
        <BSPagination.Last
          onClick={() => onPageChange(totalPages)}
          disabled={currentPage === totalPages}
        />
      )}
    </BSPagination>
  );
};

export default Pagination;