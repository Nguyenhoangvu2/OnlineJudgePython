// frontend/src/hooks/usePagination.ts

import { useState, useCallback, useMemo } from 'react';

interface UsePaginationOptions {
  initialPage?: number;
  initialPageSize?: number;
  total?: number;
  onPageChange?: (page: number, pageSize: number) => void;
}

export const usePagination = (options: UsePaginationOptions = {}) => {
  const {
    initialPage = 1,
    initialPageSize = 20,
    total = 0,
    onPageChange,
  } = options;

  const [page, setPage] = useState(initialPage);
  const [pageSize, setPageSize] = useState(initialPageSize);

  // Tổng số trang
  const totalPages = useMemo(() => {
    return Math.max(1, Math.ceil(total / pageSize));
  }, [total, pageSize]);

  // Vị trí bắt đầu (offset) cho truy vấn dữ liệu
  const offset = useMemo(() => {
    return (page - 1) * pageSize;
  }, [page, pageSize]);

  // Kiểm tra có trang tiếp theo không
  const hasNext = useMemo(() => {
    return page < totalPages;
  }, [page, totalPages]);

  // Kiểm tra có trang trước không
  const hasPrev = useMemo(() => {
    return page > 1;
  }, [page]);

  // Chuyển đến trang tiếp theo
  const nextPage = useCallback(() => {
    if (hasNext) {
      const newPage = page + 1;
      setPage(newPage);
      onPageChange?.(newPage, pageSize);
    }
  }, [hasNext, page, pageSize, onPageChange]);

  // Chuyển đến trang trước
  const prevPage = useCallback(() => {
    if (hasPrev) {
      const newPage = page - 1;
      setPage(newPage);
      onPageChange?.(newPage, pageSize);
    }
  }, [hasPrev, page, pageSize, onPageChange]);

  // Chuyển đến trang cụ thể
  const goToPage = useCallback((newPage: number) => {
    const validPage = Math.max(1, Math.min(newPage, totalPages));
    if (validPage !== page) {
      setPage(validPage);
      onPageChange?.(validPage, pageSize);
    }
  }, [page, pageSize, totalPages, onPageChange]);

  // Thay đổi số lượng item trên mỗi trang
  const changePageSize = useCallback((newPageSize: number) => {
    const newTotalPages = Math.max(1, Math.ceil(total / newPageSize));
    const newPage = Math.min(page, newTotalPages);
    setPageSize(newPageSize);
    setPage(newPage);
    onPageChange?.(newPage, newPageSize);
  }, [page, total, onPageChange]);

  // Đặt lại phân trang về giá trị ban đầu
  const reset = useCallback(() => {
    setPage(initialPage);
    setPageSize(initialPageSize);
  }, [initialPage, initialPageSize]);

  return {
    page,
    pageSize,
    total,
    totalPages,
    offset,
    hasNext,
    hasPrev,
    nextPage,
    prevPage,
    goToPage,
    changePageSize,
    reset,
  };
};

export default usePagination;