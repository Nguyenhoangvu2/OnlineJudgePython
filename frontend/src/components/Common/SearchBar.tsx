// frontend/src/components/Common/SearchBar.tsx

import React, { useState, useEffect } from 'react';
import { Form, InputGroup, Button } from 'react-bootstrap';
import { FaSearch, FaTimes } from 'react-icons/fa';
import { useDebounce } from '../../hooks';

interface SearchBarProps {
  onSearch: (query: string) => void;
  placeholder?: string;
  initialValue?: string;
  debounceMs?: number;
  className?: string;
  showClearButton?: boolean;
  disabled?: boolean;
}

export const SearchBar: React.FC<SearchBarProps> = ({
  onSearch,
  placeholder = 'Tìm kiếm...',
  initialValue = '',
  debounceMs = 500,
  className = '',
  showClearButton = true,
  disabled = false,
}) => {
  const [value, setValue] = useState(initialValue);
  const debouncedValue = useDebounce(value, debounceMs);

  // Gọi onSearch khi giá trị debounce thay đổi
  useEffect(() => {
    if (debouncedValue !== initialValue) {
      onSearch(debouncedValue);
    }
  }, [debouncedValue, initialValue, onSearch]);

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setValue(e.target.value);
  };

  const handleClear = () => {
    setValue('');
    onSearch('');
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSearch(value);
  };

  return (
    <form onSubmit={handleSubmit} className={className}>
      <InputGroup>
        <Form.Control
          type="text"
          placeholder={placeholder}
          value={value}
          onChange={handleChange}
          disabled={disabled}
          aria-label="Tìm kiếm"
        />
        {value && showClearButton && (
          <Button
            variant="outline-secondary"
            onClick={handleClear}
            type="button"
            title="Xóa tìm kiếm"
            disabled={disabled}
          >
            <FaTimes />
          </Button>
        )}
        <Button variant="primary" type="submit" disabled={disabled}>
          <FaSearch className="me-1" />
          Tìm kiếm
        </Button>
      </InputGroup>
    </form>
  );
};

export default SearchBar;