// frontend/src/utils/validators.ts

// Validate email
export const isValidEmail = (email: string): boolean => {
  const emailRegex = /^[^\s@]+@([^\s@.,]+\.)+[^\s@.,]{2,}$/;
  return emailRegex.test(email);
};

// Validate username
export const isValidUsername = (username: string): boolean => {
  const usernameRegex = /^[a-zA-Z0-9_]{3,50}$/;
  return usernameRegex.test(username);
};

// Validate password strength
export const validatePassword = (password: string): { isValid: boolean; errors: string[] } => {
  const errors: string[] = [];
  
  if (password.length < 6) {
    errors.push('Mật khẩu phải có ít nhất 6 ký tự');
  }
  if (password.length > 100) {
    errors.push('Mật khẩu không được quá 100 ký tự');
  }
  if (!/[A-Za-z]/.test(password)) {
    errors.push('Mật khẩu phải chứa ít nhất 1 chữ cái');
  }
  if (!/\d/.test(password)) {
    errors.push('Mật khẩu phải chứa ít nhất 1 chữ số');
  }
  
  return {
    isValid: errors.length === 0,
    errors,
  };
};

// Validate phone number
export const isValidPhone = (phone: string): boolean => {
  const phoneRegex = /^[0-9]{10,15}$/;
  return phoneRegex.test(phone);
};

// Validate student ID
export const isValidStudentId = (studentId: string): boolean => {
  const studentIdRegex = /^[0-9]{8,10}$/;
  return studentIdRegex.test(studentId);
};

// Validate URL
export const isValidUrl = (url: string): boolean => {
  try {
    new URL(url);
    return true;
  } catch {
    return false;
  }
};

// Validate code size
export const isValidCodeSize = (code: string, maxSizeKB: number = 100): boolean => {
  const sizeBytes = new Blob([code]).size;
  const maxBytes = maxSizeKB * 1024;
  return sizeBytes <= maxBytes;
};

// Validate required fields
export const isRequired = (value: any): boolean => {
  if (value === null || value === undefined) return false;
  if (typeof value === 'string') return value.trim().length > 0;
  if (Array.isArray(value)) return value.length > 0;
  return true;
};

// Validate min length
export const minLength = (value: string, length: number): boolean => {
  return value.length >= length;
};

// Validate max length
export const maxLength = (value: string, length: number): boolean => {
  return value.length <= length;
};

// Validate number range
export const isInRange = (value: number, min: number, max: number): boolean => {
  return value >= min && value <= max;
};

// Validate positive number
export const isPositive = (value: number): boolean => {
  return value > 0;
};

// Validation result interface
export interface ValidationResult {
  isValid: boolean;
  errors: Record<string, string>;
}

// Validate form data
export const validateForm = <T extends Record<string, any>>(
  data: T,
  rules: Record<keyof T, (value: any) => string | null>
): ValidationResult => {
  const errors: Record<string, string> = {};
  let isValid = true;
  
  for (const [field, validator] of Object.entries(rules)) {
    const error = validator(data[field]);
    if (error) {
      errors[field] = error;
      isValid = false;
    }
  }
  
  return { isValid, errors };
};