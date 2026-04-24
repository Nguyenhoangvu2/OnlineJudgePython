// frontend/src/components/Dashboard/ActivityChart.tsx

import React from 'react';
import { Card } from 'react-bootstrap';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Title,
  Tooltip,
  Legend,
  Filler,
} from 'chart.js';
import { Line, Bar } from 'react-chartjs-2';

// Đăng ký các thành phần của Chart.js
ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Title,
  Tooltip,
  Legend,
  Filler
);

interface ActivityChartProps {
  data: Array<{ date: string; submissions: number; accepted: number }>;
  type?: 'line' | 'bar';
  title?: string;
}

export const ActivityChart: React.FC<ActivityChartProps> = ({
  data,
  type = 'line',
  title = 'Tổng quan hoạt động',
}) => {
  const labels = data.map((item) => item.date);
  const submissionsData = data.map((item) => item.submissions);
  const acceptedData = data.map((item) => item.accepted);

  const chartData = {
    labels,
    datasets: [
      {
        label: 'Bài nộp',
        data: submissionsData,
        borderColor: 'rgb(59, 130, 246)',
        backgroundColor: type === 'line' ? 'rgba(59, 130, 246, 0.1)' : 'rgba(59, 130, 246, 0.6)',
        borderWidth: 2,
        pointRadius: 4,
        pointHoverRadius: 6,
        fill: type === 'line',
        tension: 0.3,
      },
      {
        label: 'Bài chấp nhận',
        data: acceptedData,
        borderColor: 'rgb(34, 197, 94)',
        backgroundColor: type === 'line' ? 'rgba(34, 197, 94, 0.1)' : 'rgba(34, 197, 94, 0.6)',
        borderWidth: 2,
        pointRadius: 4,
        pointHoverRadius: 6,
        fill: type === 'line',
        tension: 0.3,
      },
    ],
  };

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: 'top' as const,
      },
      tooltip: {
        mode: 'index' as const,
        intersect: false,
      },
    },
    scales: {
      y: {
        beginAtZero: true,
        ticks: {
          stepSize: 1,
        },
      },
    },
  };

  const ChartComponent = type === 'line' ? Line : Bar;

  return (
    <Card className="shadow-sm h-100">
      <Card.Header className="bg-white border-bottom">
        <h6 className="mb-0 fw-semibold">{title}</h6>
      </Card.Header>
      <Card.Body style={{ height: '300px' }}>
        <ChartComponent data={chartData} options={options} />
      </Card.Body>
    </Card>
  );
};

export default ActivityChart;