// frontend/src/pages/problems/ProblemCreate.tsx

import React, { useState } from 'react';
import { Container, Row, Col, Card, Form, Button, Tab, Tabs, Alert } from 'react-bootstrap';
import { useNavigate } from 'react-router-dom';
import { FaSave, FaTimes, FaPlus, FaTrash, FaMicrochip } from 'react-icons/fa';
import { useProblemStore } from '../../store/problemStore';
import { showToast } from '../../components/Common';
import { DIFFICULTY_LEVELS } from '../../utils/constants';

interface TestCase {
  input_data: string;
  expected_output: string;
  is_sample: boolean;
  weight: number;
  description?: string;
}

type Difficulty = 'easy' | 'medium' | 'hard';

export const ProblemCreate: React.FC = () => {
  const navigate = useNavigate();
  const { createProblem, isLoading } = useProblemStore();
  
  const [activeTab, setActiveTab] = useState('basic');
  const [formData, setFormData] = useState({
    title: '',
    description: '',
    input_description: '',
    output_description: '',
    sample_input: '',
    sample_output: '',
    explanation: '',
    constraints: '',
    time_limit: 1.0,
    memory_limit: 128,     // ✅ Theo đề cương: RAM < 128MB
    cpu_limit: 0.5,        // ✅ Theo đề cương: CPU < 0.5 Core
    difficulty: 'medium' as Difficulty,
    tags: '',
    is_public: true,
  });
  
  const [testcases, setTestcases] = useState<TestCase[]>([
    { input_data: '', expected_output: '', is_sample: true, weight: 1.0, description: '' },
  ]);
  
  const [errors, setErrors] = useState<Record<string, string>>({});

  // ================= VALIDATION =================
  const validate = (): boolean => {
    const newErrors: Record<string, string> = {};
    
    // Basic validation
    if (!formData.title.trim()) newErrors.title = 'Vui lòng nhập tiêu đề';
    if (!formData.description.trim()) newErrors.description = 'Vui lòng nhập mô tả';
    
    // Test cases validation
    if (testcases.length === 0) {
      newErrors.testcases = 'Cần ít nhất một bộ test case';
    }
    
    for (let i = 0; i < testcases.length; i++) {
      if (!testcases[i].input_data.trim()) {
        newErrors[`testcase_${i}_input`] = 'Vui lòng nhập dữ liệu đầu vào';
      }
      if (!testcases[i].expected_output.trim()) {
        newErrors[`testcase_${i}_output`] = 'Vui lòng nhập đầu ra mong đợi';
      }
    }
    
    // ✅ Resource limits validation (theo đề cương PI 1.3)
    if (formData.memory_limit < 64) {
      newErrors.memory_limit = 'Giới hạn bộ nhớ tối thiểu là 64MB';
    }
    if (formData.memory_limit > 128) {
      newErrors.memory_limit = 'Giới hạn bộ nhớ không được vượt quá 128MB (theo yêu cầu đề cương)';
    }
    
    if (formData.cpu_limit < 0.1) {
      newErrors.cpu_limit = 'Giới hạn CPU tối thiểu là 0.1 cores';
    }
    if (formData.cpu_limit > 0.5) {
      newErrors.cpu_limit = 'Giới hạn CPU không được vượt quá 0.5 cores (theo yêu cầu đề cương)';
    }
    
    if (formData.time_limit < 0.1) {
      newErrors.time_limit = 'Giới hạn thời gian tối thiểu là 0.1 giây';
    }
    if (formData.time_limit > 10) {
      newErrors.time_limit = 'Giới hạn thời gian tối đa là 10 giây';
    }
    
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  // ================= SUBMIT HANDLER =================
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!validate()) return;
    
    const problemData = {
      title: formData.title.trim(),
      description: formData.description.trim(),
      input_description: formData.input_description?.trim() || undefined,
      output_description: formData.output_description?.trim() || undefined,
      sample_input: formData.sample_input?.trim() || undefined,
      sample_output: formData.sample_output?.trim() || undefined,
      explanation: formData.explanation?.trim() || undefined,
      constraints: formData.constraints?.trim() || undefined,
      time_limit: formData.time_limit,
      memory_limit: formData.memory_limit,
      cpu_limit: formData.cpu_limit,           // ✅ Thêm CPU limit
      difficulty: formData.difficulty,
      tags: formData.tags?.trim() || undefined,
      is_public: formData.is_public,
      testcases: testcases.map(tc => ({
        input_data: tc.input_data.trim(),
        expected_output: tc.expected_output.trim(),
        is_sample: tc.is_sample,
        weight: tc.weight,
        description: tc.description?.trim() || undefined,
      })),
    };
    
    const result = await createProblem(problemData);
    if (result) {
      showToast({ 
        message: `Tạo bài tập "${result.title}" thành công!`, 
        type: 'success' 
      });
      navigate(`/problems/${result.id}`);
    }
  };

  // ================= TEST CASE MANAGEMENT =================
  const addTestCase = () => {
    setTestcases([
      ...testcases,
      { input_data: '', expected_output: '', is_sample: false, weight: 1.0, description: '' },
    ]);
  };

  const removeTestCase = (index: number) => {
    if (testcases.length === 1) {
      showToast({ message: 'Cần ít nhất một bộ test case', type: 'warning' });
      return;
    }
    setTestcases(testcases.filter((_, i) => i !== index));
  };

  const updateTestCase = (index: number, field: keyof TestCase, value: any) => {
    const updated = [...testcases];
    updated[index] = { ...updated[index], [field]: value };
    setTestcases(updated);
  };

  // ================= RENDER =================
  return (
    <Container fluid className="py-4">
      <Row className="mb-4">
        <Col>
          <h2 className="mb-1">Tạo bài tập mới</h2>
          <p className="text-muted">
            Thêm một thử thách lập trình mới - Tuân thủ đề cương: RAM ≤ 128MB, CPU ≤ 0.5 cores
          </p>
        </Col>
      </Row>

      <Form onSubmit={handleSubmit}>
        <Row>
          <Col lg={8}>
            <Card className="shadow-sm mb-4">
              <Card.Header className="bg-white border-bottom">
                <Tabs
                  activeKey={activeTab}
                  onSelect={(k) => setActiveTab(k || 'basic')}
                  className="mb-0"
                >
                  <Tab eventKey="basic" title="📝 Thông tin cơ bản" />
                  <Tab eventKey="testcases" title="🧪 Bộ test" />
                  <Tab eventKey="advanced" title="⚙️ Nâng cao" />
                </Tabs>
              </Card.Header>
              <Card.Body>
                {/* ================= TAB 1: BASIC INFO ================= */}
                {activeTab === 'basic' && (
                  <>
                    <Form.Group className="mb-3">
                      <Form.Label>Tiêu đề *</Form.Label>
                      <Form.Control
                        type="text"
                        placeholder="Ví dụ: Tính tổng hai số"
                        value={formData.title}
                        onChange={(e) => setFormData({ ...formData, title: e.target.value })}
                        isInvalid={!!errors.title}
                      />
                      <Form.Control.Feedback type="invalid">{errors.title}</Form.Control.Feedback>
                    </Form.Group>

                    <Form.Group className="mb-3">
                      <Form.Label>Mô tả *</Form.Label>
                      <Form.Control
                        as="textarea"
                        rows={6}
                        placeholder="Mô tả chi tiết bài toán..."
                        value={formData.description}
                        onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                        isInvalid={!!errors.description}
                      />
                      <Form.Control.Feedback type="invalid">{errors.description}</Form.Control.Feedback>
                      <Form.Text className="text-muted">Hỗ trợ định dạng Markdown</Form.Text>
                    </Form.Group>

                    <Row>
                      <Col md={6}>
                        <Form.Group className="mb-3">
                          <Form.Label>Mô tả đầu vào</Form.Label>
                          <Form.Control
                            as="textarea"
                            rows={3}
                            placeholder="Mô tả định dạng dữ liệu đầu vào..."
                            value={formData.input_description}
                            onChange={(e) => setFormData({ ...formData, input_description: e.target.value })}
                          />
                        </Form.Group>
                      </Col>
                      <Col md={6}>
                        <Form.Group className="mb-3">
                          <Form.Label>Mô tả đầu ra</Form.Label>
                          <Form.Control
                            as="textarea"
                            rows={3}
                            placeholder="Mô tả định dạng dữ liệu đầu ra..."
                            value={formData.output_description}
                            onChange={(e) => setFormData({ ...formData, output_description: e.target.value })}
                          />
                        </Form.Group>
                      </Col>
                    </Row>

                    <Row>
                      <Col md={6}>
                        <Form.Group className="mb-3">
                          <Form.Label>Đầu vào mẫu</Form.Label>
                          <Form.Control
                            as="textarea"
                            rows={3}
                            placeholder="5 3"
                            value={formData.sample_input}
                            onChange={(e) => setFormData({ ...formData, sample_input: e.target.value })}
                          />
                        </Form.Group>
                      </Col>
                      <Col md={6}>
                        <Form.Group className="mb-3">
                          <Form.Label>Đầu ra mẫu</Form.Label>
                          <Form.Control
                            as="textarea"
                            rows={3}
                            placeholder="8"
                            value={formData.sample_output}
                            onChange={(e) => setFormData({ ...formData, sample_output: e.target.value })}
                          />
                        </Form.Group>
                      </Col>
                    </Row>

                    <Form.Group className="mb-3">
                      <Form.Label>Giải thích (Tùy chọn)</Form.Label>
                      <Form.Control
                        as="textarea"
                        rows={3}
                        placeholder="Giải thích về input/output mẫu..."
                        value={formData.explanation}
                        onChange={(e) => setFormData({ ...formData, explanation: e.target.value })}
                      />
                    </Form.Group>
                  </>
                )}

                {/* ================= TAB 2: TEST CASES ================= */}
                {activeTab === 'testcases' && (
                  <>
                    {errors.testcases && (
                      <Alert variant="danger" className="mb-3">
                        {errors.testcases}
                      </Alert>
                    )}
                    
                    {testcases.map((tc, index) => (
                      <Card key={index} className="mb-3">
                        <Card.Header className="d-flex justify-content-between align-items-center">
                          <strong>
                            {tc.is_sample ? '📋 Bộ test mẫu' : '🔒 Bộ test ẩn'} {index + 1}
                          </strong>
                          <Button 
                            variant="outline-danger" 
                            size="sm" 
                            onClick={() => removeTestCase(index)}
                            disabled={testcases.length === 1}
                          >
                            <FaTrash className="me-1" />
                            Xóa
                          </Button>
                        </Card.Header>
                        <Card.Body>
                          <Row>
                            <Col md={6}>
                              <Form.Group className="mb-2">
                                <Form.Label>Dữ liệu đầu vào *</Form.Label>
                                <Form.Control
                                  as="textarea"
                                  rows={3}
                                  value={tc.input_data}
                                  onChange={(e) => updateTestCase(index, 'input_data', e.target.value)}
                                  isInvalid={!!errors[`testcase_${index}_input`]}
                                />
                                <Form.Control.Feedback type="invalid">
                                  {errors[`testcase_${index}_input`]}
                                </Form.Control.Feedback>
                              </Form.Group>
                            </Col>
                            <Col md={6}>
                              <Form.Group className="mb-2">
                                <Form.Label>Đầu ra mong đợi *</Form.Label>
                                <Form.Control
                                  as="textarea"
                                  rows={3}
                                  value={tc.expected_output}
                                  onChange={(e) => updateTestCase(index, 'expected_output', e.target.value)}
                                  isInvalid={!!errors[`testcase_${index}_output`]}
                                />
                                <Form.Control.Feedback type="invalid">
                                  {errors[`testcase_${index}_output`]}
                                </Form.Control.Feedback>
                              </Form.Group>
                            </Col>
                          </Row>
                          <Row>
                            <Col md={4}>
                              <Form.Group className="mb-2">
                                <Form.Check
                                  type="checkbox"
                                  label="📌 Bộ test mẫu (hiển thị cho sinh viên)"
                                  checked={tc.is_sample}
                                  onChange={(e) => updateTestCase(index, 'is_sample', e.target.checked)}
                                />
                              </Form.Group>
                            </Col>
                            <Col md={4}>
                              <Form.Group className="mb-2">
                                <Form.Label>🏷️ Trọng số điểm</Form.Label>
                                <Form.Control
                                  type="number"
                                  step="0.5"
                                  min="0.5"
                                  max="10"
                                  value={tc.weight}
                                  onChange={(e) => updateTestCase(index, 'weight', parseFloat(e.target.value))}
                                />
                              </Form.Group>
                            </Col>
                            <Col md={4}>
                              <Form.Group className="mb-2">
                                <Form.Label>📝 Mô tả (tùy chọn)</Form.Label>
                                <Form.Control
                                  type="text"
                                  placeholder="Ví dụ: Kiểm tra với số dương"
                                  value={tc.description || ''}
                                  onChange={(e) => updateTestCase(index, 'description', e.target.value)}
                                />
                              </Form.Group>
                            </Col>
                          </Row>
                        </Card.Body>
                      </Card>
                    ))}
                    
                    <Button variant="outline-primary" onClick={addTestCase}>
                      <FaPlus className="me-2" />
                      Thêm bộ test
                    </Button>
                    
                    <Alert variant="info" className="mt-3">
                      <small>
                        <strong>💡 Lưu ý:</strong> Bộ test mẫu sẽ hiển thị cho sinh viên. 
                        Bộ test ẩn dùng để chấm điểm chi tiết. Tổng trọng số nên bằng 100.
                      </small>
                    </Alert>
                  </>
                )}

                {/* ================= TAB 3: ADVANCED ================= */}
                {activeTab === 'advanced' && (
                  <>
                    <Alert variant="warning" className="mb-3">
                      <strong>⚠️ Theo yêu cầu đề cương (PI 1.3):</strong>
                      <ul className="mb-0 mt-2">
                        <li>RAM tối đa: <strong>128MB</strong></li>
                        <li>CPU tối đa: <strong>0.5 cores</strong></li>
                        <li>Thời gian tối đa: <strong>10 giây</strong></li>
                      </ul>
                    </Alert>

                    <Row>
                      <Col md={6}>
                        <Form.Group className="mb-3">
                          <Form.Label>⏱️ Giới hạn thời gian (giây)</Form.Label>
                          <Form.Control
                            type="number"
                            step="0.5"
                            min="0.5"
                            max="10"
                            value={formData.time_limit}
                            onChange={(e) => setFormData({ ...formData, time_limit: parseFloat(e.target.value) })}
                            isInvalid={!!errors.time_limit}
                          />
                          <Form.Control.Feedback type="invalid">{errors.time_limit}</Form.Control.Feedback>
                          <Form.Text className="text-muted">
                            Thời gian chạy tối đa cho mỗi test case
                          </Form.Text>
                        </Form.Group>
                      </Col>
                      <Col md={6}>
                        <Form.Group className="mb-3">
                          <Form.Label>💾 Giới hạn bộ nhớ (MB)</Form.Label>
                          <Form.Control
                            type="number"
                            step="16"
                            min="64"
                            max="128"
                            value={formData.memory_limit}
                            onChange={(e) => setFormData({ ...formData, memory_limit: parseInt(e.target.value) })}
                            isInvalid={!!errors.memory_limit}
                          />
                          <Form.Control.Feedback type="invalid">{errors.memory_limit}</Form.Control.Feedback>
                          <Form.Text className="text-muted">
                            🔴 Theo đề cương: RAM &lt; 128MB
                          </Form.Text>
                        </Form.Group>
                      </Col>
                    </Row>

                    <Row>
                      <Col md={6}>
                        <Form.Group className="mb-3">
                          <Form.Label>
                            <FaMicrochip className="me-1" />
                            Giới hạn CPU (cores)
                          </Form.Label>
                          <Form.Control
                            type="number"
                            step="0.1"
                            min="0.1"
                            max="0.5"
                            value={formData.cpu_limit}
                            onChange={(e) => setFormData({ ...formData, cpu_limit: parseFloat(e.target.value) })}
                            isInvalid={!!errors.cpu_limit}
                          />
                          <Form.Control.Feedback type="invalid">{errors.cpu_limit}</Form.Control.Feedback>
                          <Form.Text className="text-muted">
                            🔴 Theo đề cương: CPU &lt; 0.5 cores
                          </Form.Text>
                        </Form.Group>
                      </Col>
                      <Col md={6}>
                        <Form.Group className="mb-3">
                          <Form.Label>🎯 Độ khó</Form.Label>
                          <Form.Select
                            value={formData.difficulty}
                            onChange={(e) => setFormData({ ...formData, difficulty: e.target.value as Difficulty })}
                          >
                            {Object.entries(DIFFICULTY_LEVELS).map(([key, value]) => (
                              <option key={key} value={key}>
                                {value.icon} {value.label}
                              </option>
                            ))}
                          </Form.Select>
                        </Form.Group>
                      </Col>
                    </Row>

                    <Form.Group className="mb-3">
                      <Form.Label>🏷️ Thẻ (phân cách bằng dấu phẩy)</Form.Label>
                      <Form.Control
                        type="text"
                        placeholder="Ví dụ: mảng, chuỗi, quy hoạch động"
                        value={formData.tags}
                        onChange={(e) => setFormData({ ...formData, tags: e.target.value })}
                      />
                      <Form.Text className="text-muted">
                        Tối đa 10 thẻ, mỗi thẻ cách nhau bằng dấu phẩy
                      </Form.Text>
                    </Form.Group>

                    <Form.Group className="mb-3">
                      <Form.Label>📋 Ràng buộc</Form.Label>
                      <Form.Control
                        as="textarea"
                        rows={3}
                        placeholder="Ví dụ: 1 ≤ n ≤ 10^5"
                        value={formData.constraints}
                        onChange={(e) => setFormData({ ...formData, constraints: e.target.value })}
                      />
                    </Form.Group>

                    <hr />

                    <Form.Group>
                      <Form.Check
                        type="checkbox"
                        label="🌍 Công khai bài tập"
                        checked={formData.is_public}
                        onChange={(e) => setFormData({ ...formData, is_public: e.target.checked })}
                      />
                      <Form.Text className="text-muted">
                        Bài tập riêng tư chỉ hiển thị với bạn và quản trị viên
                      </Form.Text>
                    </Form.Group>
                  </>
                )}
              </Card.Body>
            </Card>
          </Col>

          {/* ================= SIDEBAR ================= */}
          <Col lg={4}>
            <Card className="shadow-sm mb-4">
              <Card.Header className="bg-white border-bottom">
                <h6 className="mb-0 fw-semibold">✅ Thao tác</h6>
              </Card.Header>
              <Card.Body>
                <div className="d-grid gap-2">
                  <Button type="submit" variant="primary" disabled={isLoading}>
                    <FaSave className="me-2" />
                    {isLoading ? 'Đang tạo...' : 'Tạo bài tập'}
                  </Button>
                  <Button variant="outline-secondary" onClick={() => navigate('/problems')}>
                    <FaTimes className="me-2" />
                    Hủy
                  </Button>
                </div>
              </Card.Body>
            </Card>

            <Card className="shadow-sm">
              <Card.Header className="bg-white border-bottom">
                <h6 className="mb-0 fw-semibold">💡 Mẹo tạo bài tập</h6>
              </Card.Header>
              <Card.Body>
                <ul className="text-muted small mb-0">
                  <li>Viết mô tả bài tập rõ ràng, dễ hiểu</li>
                  <li>Bao gồm ít nhất 1 bộ test mẫu</li>
                  <li>Thêm bộ test ẩn để chấm điểm chi tiết</li>
                  <li className="text-danger">
                    ⚠️ Theo đề cương: RAM ≤ 128MB, CPU ≤ 0.5 cores
                  </li>
                  <li>Tổng trọng số các test case nên bằng 100</li>
                  <li>Sử dụng thẻ để phân loại bài tập</li>
                  <li>Preview bài tập trước khi public</li>
                </ul>
              </Card.Body>
            </Card>

            <Card className="shadow-sm mt-3">
              <Card.Header className="bg-white border-bottom">
                <h6 className="mb-0 fw-semibold">📊 Tổng quan</h6>
              </Card.Header>
              <Card.Body>
                <div className="small">
                  <div className="d-flex justify-content-between mb-2">
                    <span className="text-muted">Số bộ test:</span>
                    <strong>{testcases.length}</strong>
                  </div>
                  <div className="d-flex justify-content-between mb-2">
                    <span className="text-muted">Bộ test mẫu:</span>
                    <strong>{testcases.filter(t => t.is_sample).length}</strong>
                  </div>
                  <div className="d-flex justify-content-between mb-2">
                    <span className="text-muted">Bộ test ẩn:</span>
                    <strong>{testcases.filter(t => !t.is_sample).length}</strong>
                  </div>
                  <hr />
                  <div className="d-flex justify-content-between">
                    <span className="text-muted">Tổng trọng số:</span>
                    <strong>{testcases.reduce((sum, t) => sum + t.weight, 0)}</strong>
                  </div>
                </div>
              </Card.Body>
            </Card>
          </Col>
        </Row>
      </Form>
    </Container>
  );
};

export default ProblemCreate;