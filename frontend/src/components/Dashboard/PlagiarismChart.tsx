// frontend/src/components/Dashboard/PlagiarismChart.tsx

import React from 'react';
import { Card } from 'react-bootstrap';
import { Pie, Doughnut } from 'react-chartjs-2';
import { Chart as ChartJS, ArcElement, Tooltip, Legend } from 'chart.js';

ChartJS.register(ArcElement, Tooltip, Legend);

interface PlagiarismChartProps {
  data: {
    high_risk: number;
    medium_risk: number;
    low_risk: number;
    no_risk: number;
  };
  title?: string;
  type?: 'pie' | 'doughnut';
}

export const PlagiarismChart: React.FC<PlagiarismChartProps> = ({
  data,
  title = 'Phân bố rủi ro đạo văn',
  type = 'doughnut',
}) => {
  const chartData = {
    labels: ['Rủi ro cao', 'Rủi ro trung bình', 'Rủi ro thấp', 'Không rủi ro'],
    datasets: [
      {
        data: [data.high_risk, data.medium_risk, data.low_risk, data.no_risk],
        backgroundColor: ['#dc3545', '#ffc107', '#0dcaf0', '#198754'],
        borderWidth: 0,
      },
    ],
  };

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: 'bottom' as const,
      },
      tooltip: {
        callbacks: {
          label: (context: any) => {
            const label = context.label || '';
            const value = context.raw || 0;
            const total = data.high_risk + data.medium_risk + data.low_risk + data.no_risk;
            const percentage = total > 0 ? ((value / total) * 100).toFixed(1) : 0;
            return `${label}: ${value} (${percentage}%)`;
          },
        },
      },
    },
  };

  const ChartComponent = type === 'pie' ? Pie : Doughnut;

  return (
    <Card className="shadow-sm h-100">
      <Card.Header className="bg-white border-bottom">
        <h6 className="mb-0 fw-semibold">{title}</h6>
      </Card.Header>
      <Card.Body style={{ height: '280px' }}>
        <ChartComponent data={chartData} options={options} />
      </Card.Body>
    </Card>
  );
};

export default PlagiarismChart;