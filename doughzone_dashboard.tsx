import React, { useState, useMemo, useEffect } from 'react';
import { BarChart, Bar, LineChart, Line, PieChart, Pie, Cell, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, AreaChart, Area } from 'recharts';
import { TrendingUp, TrendingDown, DollarSign, Package, Star, AlertCircle, ThumbsUp, ThumbsDown, Users, ShoppingCart, Clock, RefreshCw, Database, Cloud, Upload, Send, Sparkles } from 'lucide-react';

// Enhanced sample data generators matching Toast API structure
const generateSampleSalesData = () => {
  const dates = [];
  const today = new Date();
  for (let i = 29; i >= 0; i--) {
    const date = new Date(today);
    date.setDate(date.getDate() - i);
    const dayOfWeek = date.getDay();
    const isWeekend = dayOfWeek === 0 || dayOfWeek === 6;
    
    dates.push({
      date: date.toISOString().split('T')[0],
      revenue: Math.floor(Math.random() * (isWeekend ? 7000 : 4000)) + (isWeekend ? 4000 : 3000),
      orders: Math.floor(Math.random() * (isWeekend ? 200 : 120)) + (isWeekend ? 120 : 80),
      avgOrderValue: 0,
      tips: Math.floor(Math.random() * 800) + 400,
      discounts: Math.floor(Math.random() * 300) + 100,
      taxAmount: 0,
      deliveryOrders: 0,
      dineInOrders: 0,
      takeoutOrders: 0
    });
  }
  return dates.map(d => {
    const avgOrderValue = +(d.revenue / d.orders).toFixed(2);
    const taxAmount = +(d.revenue * 0.0965).toFixed(2);
    const deliveryPct = 0.45;
    const dineInPct = 0.35;
    const takeoutPct = 0.20;
    
    return {
      ...d, 
      avgOrderValue,
      taxAmount,
      deliveryOrders: Math.floor(d.orders * deliveryPct),
      dineInOrders: Math.floor(d.orders * dineInPct),
      takeoutOrders: Math.floor(d.orders * takeoutPct)
    };
  });
};

const generateMenuPerformance = () => [
  { item: 'Margherita Pizza', category: 'Pizza', orderCount: 342, revenue: 5130, avgPrice: 15.00 },
  { item: 'Pepperoni Pizza', category: 'Pizza', orderCount: 456, revenue: 7752, avgPrice: 17.00 },
  { item: 'Garlic Knots', category: 'Appetizer', orderCount: 287, revenue: 1722, avgPrice: 6.00 },
  { item: 'Caesar Salad', category: 'Salad', orderCount: 198, revenue: 1782, avgPrice: 9.00 },
  { item: 'Tiramisu', category: 'Dessert', orderCount: 145, revenue: 1160, avgPrice: 8.00 },
  { item: 'Meat Lovers Pizza', category: 'Pizza', orderCount: 289, revenue: 5780, avgPrice: 20.00 },
  { item: 'Veggie Supreme', category: 'Pizza', orderCount: 213, revenue: 3621, avgPrice: 17.00 },
  { item: 'Mozzarella Sticks', category: 'Appetizer', orderCount: 167, revenue: 1336, avgPrice: 8.00 }
];

const generateInventoryData = () => [
  { item: 'Flour (lbs)', stock: 450, reorderLevel: 200, status: 'good', unitCost: 0.85, lastOrdered: '2024-11-05' },
  { item: 'Yeast (oz)', stock: 85, reorderLevel: 100, status: 'low', unitCost: 0.12, lastOrdered: '2024-11-08' },
  { item: 'Cheese (lbs)', stock: 180, reorderLevel: 150, status: 'good', unitCost: 4.50, lastOrdered: '2024-11-09' },
  { item: 'Pepperoni (lbs)', stock: 45, reorderLevel: 80, status: 'critical', unitCost: 6.25, lastOrdered: '2024-11-01' },
  { item: 'Tomato Sauce (gal)', stock: 95, reorderLevel: 50, status: 'good', unitCost: 12.00, lastOrdered: '2024-11-10' },
  { item: 'Dough Balls', stock: 320, reorderLevel: 200, status: 'good', unitCost: 1.20, lastOrdered: '2024-11-11' },
  { item: 'Olive Oil (gal)', stock: 28, reorderLevel: 30, status: 'low', unitCost: 15.50, lastOrdered: '2024-11-03' },
  { item: 'Fresh Basil (oz)', stock: 62, reorderLevel: 40, status: 'good', unitCost: 0.45, lastOrdered: '2024-11-11' }
];

const generateReviewData = () => [
  { id: 1, date: '2024-11-10', rating: 5, text: 'Amazing pizza! The crust was perfect and toppings were fresh. Will definitely order again!', sentiment: 'positive', category: 'food_quality', orderGuid: 'ORD-1234' },
  { id: 2, date: '2024-11-10', rating: 2, text: 'Delivery took over an hour and the pizza arrived cold. Very disappointed.', sentiment: 'negative', category: 'delivery', orderGuid: 'ORD-1235' },
  { id: 3, date: '2024-11-09', rating: 5, text: 'Best dough in town! Love the authenticity and flavor.', sentiment: 'positive', category: 'food_quality', orderGuid: 'ORD-1236' },
  { id: 4, date: '2024-11-09', rating: 4, text: 'Good pizza, but a bit pricey compared to competitors.', sentiment: 'neutral', category: 'price', orderGuid: 'ORD-1237' },
  { id: 5, date: '2024-11-08', rating: 1, text: 'Rude staff member at pickup. Pizza was okay but service ruined the experience.', sentiment: 'negative', category: 'service', orderGuid: 'ORD-1238' },
  { id: 6, date: '2024-11-08', rating: 5, text: 'Excellent customer service! They fixed my order issue immediately.', sentiment: 'positive', category: 'service', orderGuid: 'ORD-1239' },
  { id: 7, date: '2024-11-07', rating: 3, text: 'Pizza was fine, nothing special. Average experience overall.', sentiment: 'neutral', category: 'food_quality', orderGuid: 'ORD-1240' },
  { id: 8, date: '2024-11-07', rating: 5, text: 'The garlic knots are to die for! Great value for money.', sentiment: 'positive', category: 'food_quality', orderGuid: 'ORD-1241' },
  { id: 9, date: '2024-11-06', rating: 4, text: 'Fast delivery and hot pizza. Only complaint is the size could be bigger.', sentiment: 'positive', category: 'delivery', orderGuid: 'ORD-1242' },
  { id: 10, date: '2024-11-06', rating: 2, text: 'Wrong toppings on my pizza. Had to wait for a replacement.', sentiment: 'negative', category: 'order_accuracy', orderGuid: 'ORD-1243' }
];

const generatePeakHours = () => [
  { hour: '11 AM', orders: 12 },
  { hour: '12 PM', orders: 45 },
  { hour: '1 PM', orders: 38 },
  { hour: '2 PM', orders: 22 },
  { hour: '5 PM', orders: 35 },
  { hour: '6 PM', orders: 68 },
  { hour: '7 PM', orders: 82 },
  { hour: '8 PM', orders: 56 },
  { hour: '9 PM', orders: 34 }
];

const DoughZoneDashboard = () => {
  const [activeTab, setActiveTab] = useState('overview');
  const [selectedSentiment, setSelectedSentiment] = useState('all');
  const [dataSource, setDataSource] = useState('sample');
  const [isLoading, setIsLoading] = useState(false);
  const [lastUpdated, setLastUpdated] = useState(new Date());
  const [uploadedFiles, setUploadedFiles] = useState({
    sales: null,
    menu: null,
    inventory: null,
    reviews: null
  });
  const [showUploadModal, setShowUploadModal] = useState(false);
  const [aiQuery, setAiQuery] = useState('');
  const [aiResponse, setAiResponse] = useState('');
  const [isAiThinking, setIsAiThinking] = useState(false);
  
  const [salesData, setSalesData] = useState(() => generateSampleSalesData());
  const [menuPerformance, setMenuPerformance] = useState(() => generateMenuPerformance());
  const [inventoryData, setInventoryData] = useState(() => generateInventoryData());
  const [reviewData, setReviewData] = useState(() => generateReviewData());
  const peakHours = useMemo(() => generatePeakHours(), []);

  // Calculate summary metrics
  const totalRevenue = salesData.reduce((sum, d) => sum + d.revenue, 0);
  const totalOrders = salesData.reduce((sum, d) => sum + d.orders, 0);
  const avgOrderValue = (totalRevenue / totalOrders).toFixed(2);
  const avgRating = (reviewData.reduce((sum, r) => sum + r.rating, 0) / reviewData.length).toFixed(1);
  const totalTips = salesData.reduce((sum, d) => sum + d.tips, 0);

  // Calculate trends
  const last7Days = salesData.slice(-7);
  const prev7Days = salesData.slice(-14, -7);
  const revenueChange = ((last7Days.reduce((s, d) => s + d.revenue, 0) / prev7Days.reduce((s, d) => s + d.revenue, 0)) - 1) * 100;
  const ordersChange = ((last7Days.reduce((s, d) => s + d.orders, 0) / prev7Days.reduce((s, d) => s + d.orders, 0)) - 1) * 100;

  // Review sentiment analysis
  const sentimentData = [
    { name: 'Positive', value: reviewData.filter(r => r.sentiment === 'positive').length, color: '#22c55e' },
    { name: 'Neutral', value: reviewData.filter(r => r.sentiment === 'neutral').length, color: '#eab308' },
    { name: 'Negative', value: reviewData.filter(r => r.sentiment === 'negative').length, color: '#ef4444' }
  ];

  const categoryData = [
    { name: 'Food Quality', value: reviewData.filter(r => r.category === 'food_quality').length },
    { name: 'Delivery', value: reviewData.filter(r => r.category === 'delivery').length },
    { name: 'Service', value: reviewData.filter(r => r.category === 'service').length },
    { name: 'Price', value: reviewData.filter(r => r.category === 'price').length },
    { name: 'Order Accuracy', value: reviewData.filter(r => r.category === 'order_accuracy').length }
  ];

  const orderTypeData = [
    { name: 'Delivery', value: salesData.reduce((s, d) => s + d.deliveryOrders, 0), color: '#f97316' },
    { name: 'Dine-In', value: salesData.reduce((s, d) => s + d.dineInOrders, 0), color: '#3b82f6' },
    { name: 'Takeout', value: salesData.reduce((s, d) => s + d.takeoutOrders, 0), color: '#8b5cf6' }
  ];

  const filteredReviews = selectedSentiment === 'all' 
    ? reviewData 
    : reviewData.filter(r => r.sentiment === selectedSentiment);

  const handleRefresh = () => {
    setIsLoading(true);
    setTimeout(() => {
      setLastUpdated(new Date());
      setIsLoading(false);
    }, 1000);
  };

  const parseCSV = (text) => {
    const lines = text.trim().split('\n');
    const headers = lines[0].split(',').map(h => h.trim());
    const data = [];
    
    for (let i = 1; i < lines.length; i++) {
      const values = lines[i].split(',').map(v => v.trim());
      const row = {};
      headers.forEach((header, index) => {
        const value = values[index];
        // Try to parse as number if possible
        row[header] = isNaN(value) ? value : parseFloat(value);
      });
      data.push(row);
    }
    return data;
  };

  const handleFileUpload = (event, dataType) => {
    const file = event.target.files[0];
    if (file) {
      setUploadedFiles(prev => ({ ...prev, [dataType]: file.name }));
      const reader = new FileReader();
      reader.onload = (e) => {
        try {
          const csvData = parseCSV(e.target.result);
          
          // Map CSV data to internal format based on type
          if (dataType === 'sales' && csvData.length > 0) {
            const mappedData = csvData.map(row => ({
              date: row.date || row.business_date,
              revenue: parseFloat(row.revenue) || 0,
              orders: parseInt(row.orders) || 0,
              avgOrderValue: parseFloat(row.avg_order_value || row.avgOrderValue) || 0,
              tips: parseFloat(row.tips || row.total_tips) || 0,
              discounts: parseFloat(row.discounts || row.discount_amount) || 0,
              taxAmount: parseFloat(row.tax_amount || row.taxAmount) || 0,
              deliveryOrders: parseInt(row.delivery_orders || row.deliveryOrders) || 0,
              dineInOrders: parseInt(row.dine_in_orders || row.dineInOrders) || 0,
              takeoutOrders: parseInt(row.takeout_orders || row.takeoutOrders) || 0
            }));
            setSalesData(mappedData);
          } else if (dataType === 'menu' && csvData.length > 0) {
            const mappedData = csvData.map(row => ({
              item: row.item || row.item_name || row.menu_item,
              category: row.category,
              orderCount: parseInt(row.order_count || row.orderCount || row.orders) || 0,
              revenue: parseFloat(row.revenue) || 0,
              avgPrice: parseFloat(row.avg_price || row.avgPrice || row.price) || 0
            }));
            setMenuPerformance(mappedData);
          } else if (dataType === 'inventory' && csvData.length > 0) {
            const mappedData = csvData.map(row => ({
              item: row.item || row.item_name,
              stock: parseInt(row.stock || row.current_stock) || 0,
              reorderLevel: parseInt(row.reorder_level || row.reorderLevel) || 0,
              status: row.status || 'good',
              unitCost: parseFloat(row.unit_cost || row.unitCost) || 0,
              lastOrdered: row.last_ordered || row.lastOrdered || new Date().toISOString().split('T')[0]
            }));
            setInventoryData(mappedData);
          } else if (dataType === 'reviews' && csvData.length > 0) {
            const mappedData = csvData.map((row, idx) => ({
              id: idx + 1,
              date: row.date || row.review_date,
              rating: parseInt(row.rating) || 5,
              text: row.text || row.review_text || '',
              sentiment: row.sentiment || 'neutral',
              category: row.category || 'food_quality',
              orderGuid: row.order_guid || row.orderGuid || `ORD-${idx}`
            }));
            setReviewData(mappedData);
          }
          
          setDataSource('uploaded');
          setLastUpdated(new Date());
        } catch (error) {
          alert(`Error parsing CSV file: ${error.message}`);
        }
      };
      reader.readAsText(file);
    }
  };

  const handleAiQuery = async () => {
    if (!aiQuery.trim()) return;
    
    setIsAiThinking(true);
    setAiResponse('');
    
    // Simulate AI processing
    setTimeout(() => {
      const query = aiQuery.toLowerCase();
      let response = '';
      
      if (query.includes('revenue') || query.includes('sales')) {
        response = `Based on the last 30 days, total revenue is $${totalRevenue.toLocaleString()} from ${totalOrders} orders. The average order value is $${avgOrderValue}. Revenue has ${revenueChange >= 0 ? 'increased' : 'decreased'} by ${Math.abs(revenueChange).toFixed(1)}% compared to the previous week.`;
      } else if (query.includes('best') || query.includes('top') || query.includes('popular')) {
        const topItem = menuPerformance.sort((a, b) => b.revenue - a.revenue)[0];
        response = `The top performing item is ${topItem.item} with ${topItem.orderCount} orders generating $${topItem.revenue.toLocaleString()} in revenue.`;
      } else if (query.includes('inventory') || query.includes('stock')) {
        const critical = inventoryData.filter(i => i.status === 'critical' || i.status === 'low');
        response = `Currently ${critical.length} items need attention: ${critical.map(i => i.item).join(', ')}. Critical items should be reordered immediately.`;
      } else if (query.includes('review') || query.includes('rating') || query.includes('customer')) {
        const positivePct = (sentimentData[0].value / reviewData.length * 100).toFixed(0);
        response = `Average customer rating is ${avgRating}/5.0 based on ${reviewData.length} reviews. ${positivePct}% of reviews are positive. Main feedback categories: ${categoryData.sort((a, b) => b.value - a.value).slice(0, 3).map(c => c.name).join(', ')}.`;
      } else if (query.includes('peak') || query.includes('busy') || query.includes('hour')) {
        const peakHour = peakHours.sort((a, b) => b.orders - a.orders)[0];
        response = `Peak hours are between 6-8 PM, with ${peakHour.hour} being the busiest (${peakHour.orders} orders). Lunch rush is 12-1 PM with about 45 orders.`;
      } else {
        response = `I can help you analyze:\n• Revenue and sales trends\n• Menu performance and popular items\n• Inventory status and alerts\n• Customer reviews and ratings\n• Peak hours and order patterns\n\nTry asking: "What are my top selling items?" or "Which inventory items need reordering?"`;
      }
      
      setAiResponse(response);
      setIsAiThinking(false);
    }, 1500);
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-orange-50 to-amber-50 p-6">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-6 flex justify-between items-start">
          <div>
            <h1 className="text-4xl font-bold text-orange-900 mb-2">DoughZone Analytics</h1>
            <p className="text-orange-700">Real-Time Customer Data Dashboard</p>
            <p className="text-sm text-gray-600 mt-1">Last updated: {lastUpdated.toLocaleTimeString()}</p>
          </div>
          <div className="flex gap-3">
            <button
              onClick={() => setShowUploadModal(true)}
              className="flex items-center gap-2 px-4 py-2 bg-orange-500 text-white rounded-lg hover:bg-orange-600 transition-colors"
            >
              <Upload size={16} />
              Upload Data
            </button>
            <button
              onClick={handleRefresh}
              disabled={isLoading}
              className="flex items-center gap-2 px-4 py-2 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors disabled:opacity-50"
            >
              <RefreshCw size={16} className={isLoading ? 'animate-spin' : ''} />
              Refresh
            </button>
            <select
              value={dataSource}
              onChange={(e) => setDataSource(e.target.value)}
              className="px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-orange-500"
            >
              <option value="sample">📊 Sample Data</option>
              <option value="uploaded">📁 Uploaded Data</option>
              <option value="toast" disabled>🍞 Toast API (Soon)</option>
              <option value="bigquery" disabled>☁️ BigQuery (Soon)</option>
            </select>
          </div>
        </div>

        {/* Compact Summary Cards - 2x2 Grid */}
        <div className="grid grid-cols-2 gap-3 mb-6">
          <div className="bg-white rounded-lg shadow-md p-4 border-l-4 border-orange-500">
            <div className="flex items-center justify-between">
              <div className="flex-1">
                <p className="text-xs text-gray-600 mb-1">Total Revenue (30d)</p>
                <p className="text-xl font-bold text-gray-900">${totalRevenue.toLocaleString()}</p>
                <div className="flex items-center text-xs mt-1">
                  {revenueChange >= 0 ? (
                    <><TrendingUp size={12} className="text-green-600 mr-1" />
                    <span className="text-green-600 font-medium">+{revenueChange.toFixed(1)}%</span></>
                  ) : (
                    <><TrendingDown size={12} className="text-red-600 mr-1" />
                    <span className="text-red-600 font-medium">{revenueChange.toFixed(1)}%</span></>
                  )}
                </div>
              </div>
              <DollarSign className="text-orange-500" size={28} />
            </div>
          </div>
          
          <div className="bg-white rounded-lg shadow-md p-4 border-l-4 border-blue-500">
            <div className="flex items-center justify-between">
              <div className="flex-1">
                <p className="text-xs text-gray-600 mb-1">Total Orders (30d)</p>
                <p className="text-xl font-bold text-gray-900">{totalOrders.toLocaleString()}</p>
                <div className="flex items-center text-xs mt-1">
                  {ordersChange >= 0 ? (
                    <><TrendingUp size={12} className="text-green-600 mr-1" />
                    <span className="text-green-600 font-medium">+{ordersChange.toFixed(1)}%</span></>
                  ) : (
                    <><TrendingDown size={12} className="text-red-600 mr-1" />
                    <span className="text-red-600 font-medium">{ordersChange.toFixed(1)}%</span></>
                  )}
                </div>
              </div>
              <ShoppingCart className="text-blue-500" size={28} />
            </div>
          </div>
          
          <div className="bg-white rounded-lg shadow-md p-4 border-l-4 border-green-500">
            <div className="flex items-center justify-between">
              <div className="flex-1">
                <p className="text-xs text-gray-600 mb-1">Avg Order Value</p>
                <p className="text-xl font-bold text-gray-900">${avgOrderValue}</p>
                <p className="text-xs text-gray-500 mt-1">Tips: ${totalTips.toLocaleString()}</p>
              </div>
              <Package className="text-green-500" size={28} />
            </div>
          </div>
          
          <div className="bg-white rounded-lg shadow-md p-4 border-l-4 border-yellow-500">
            <div className="flex items-center justify-between">
              <div className="flex-1">
                <p className="text-xs text-gray-600 mb-1">Customer Rating</p>
                <p className="text-xl font-bold text-gray-900">{avgRating} / 5.0</p>
                <p className="text-xs text-gray-500 mt-1">{reviewData.length} reviews</p>
              </div>
              <Star className="text-yellow-500" size={28} fill="currentColor" />
            </div>
          </div>
        </div>

        {/* Tab Navigation */}
        <div className="bg-white rounded-lg shadow-md mb-6">
          <div className="flex border-b overflow-x-auto">
            <button
              onClick={() => setActiveTab('overview')}
              className={`px-6 py-3 font-medium whitespace-nowrap ${
                activeTab === 'overview'
                  ? 'border-b-2 border-orange-500 text-orange-600'
                  : 'text-gray-600 hover:text-gray-900'
              }`}
            >
              Overview
            </button>
            <button
              onClick={() => setActiveTab('sales')}
              className={`px-6 py-3 font-medium whitespace-nowrap ${
                activeTab === 'sales'
                  ? 'border-b-2 border-orange-500 text-orange-600'
                  : 'text-gray-600 hover:text-gray-900'
              }`}
            >
              Sales Analytics
            </button>
            <button
              onClick={() => setActiveTab('menu')}
              className={`px-6 py-3 font-medium whitespace-nowrap ${
                activeTab === 'menu'
                  ? 'border-b-2 border-orange-500 text-orange-600'
                  : 'text-gray-600 hover:text-gray-900'
              }`}
            >
              Menu Performance
            </button>
            <button
              onClick={() => setActiveTab('inventory')}
              className={`px-6 py-3 font-medium whitespace-nowrap ${
                activeTab === 'inventory'
                  ? 'border-b-2 border-orange-500 text-orange-600'
                  : 'text-gray-600 hover:text-gray-900'
              }`}
            >
              Inventory
            </button>
            <button
              onClick={() => setActiveTab('reviews')}
              className={`px-6 py-3 font-medium whitespace-nowrap ${
                activeTab === 'reviews'
                  ? 'border-b-2 border-orange-500 text-orange-600'
                  : 'text-gray-600 hover:text-gray-900'
              }`}
            >
              Reviews
            </button>
          </div>
        </div>

        {/* AI Assistant Section */}
        <div className="bg-gradient-to-r from-purple-50 to-blue-50 rounded-lg shadow-md p-4 mb-6 border border-purple-200">
          <div className="flex items-start gap-3">
            <Sparkles className="text-purple-600 mt-1 flex-shrink-0" size={24} />
            <div className="flex-1">
              <h3 className="text-sm font-semibold text-gray-900 mb-2">AI Assistant</h3>
              <div className="flex gap-2">
                <input
                  type="text"
                  value={aiQuery}
                  onChange={(e) => setAiQuery(e.target.value)}
                  onKeyPress={(e) => e.key === 'Enter' && handleAiQuery()}
                  placeholder="Ask about your data... (e.g., 'What are my top selling items?')"
                  className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-purple-500 text-sm"
                />
                <button
                  onClick={handleAiQuery}
                  disabled={isAiThinking || !aiQuery.trim()}
                  className="px-4 py-2 bg-purple-600 text-white rounded-lg hover:bg-purple-700 transition-colors disabled:opacity-50 flex items-center gap-2"
                >
                  <Send size={16} />
                  Ask
                </button>
              </div>
              {isAiThinking && (
                <div className="mt-3 text-sm text-gray-600 flex items-center gap-2">
                  <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-purple-600"></div>
                  Analyzing your data...
                </div>
              )}
              {aiResponse && !isAiThinking && (
                <div className="mt-3 p-3 bg-white rounded-lg border border-purple-200">
                  <p className="text-sm text-gray-800 whitespace-pre-line">{aiResponse}</p>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Upload Modal */}
        {showUploadModal && (
          <div 
            className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4"
            onClick={() => setShowUploadModal(false)}
          >
            <div 
              className="bg-white rounded-lg shadow-xl p-6 max-w-4xl w-full max-h-[85vh] overflow-y-auto my-4"
              onClick={(e) => e.stopPropagation()}
            >
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-2xl font-bold text-gray-900">Upload Test Data (CSV Files)</h2>
                <button
                  onClick={() => setShowUploadModal(false)}
                  className="text-gray-400 hover:text-gray-600 transition-colors"
                  aria-label="Close"
                >
                  <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                  </svg>
                </button>
              </div>
              <p className="text-sm text-gray-600 mb-6">
                Upload CSV files for each data source. Each file should match the expected format below.
              </p>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
                {/* Sales Data Upload */}
                <div className="border border-gray-300 rounded-lg p-4">
                  <h3 className="font-semibold text-gray-900 mb-2 flex items-center gap-2">
                    <DollarSign size={18} className="text-orange-500" />
                    Sales Data (daily_sales.csv)
                  </h3>
                  <p className="text-xs text-gray-600 mb-3">Expected columns:</p>
                  <pre className="bg-gray-100 p-2 rounded text-xs mb-3 overflow-x-auto">
{`date,revenue,orders,avg_order_value,tips,discounts,tax_amount,delivery_orders,dine_in_orders,takeout_orders
2024-11-01,5234.50,145,36.10,456.00,123.00,505.73,65,51,29`}
                  </pre>
                  <input
                    type="file"
                    accept=".csv"
                    onChange={(e) => handleFileUpload(e, 'sales')}
                    className="w-full text-sm mb-2"
                  />
                  {uploadedFiles.sales && (
                    <p className="text-xs text-green-600 flex items-center gap-1">
                      ✓ {uploadedFiles.sales}
                    </p>
                  )}
                </div>

                {/* Menu Performance Upload */}
                <div className="border border-gray-300 rounded-lg p-4">
                  <h3 className="font-semibold text-gray-900 mb-2 flex items-center gap-2">
                    <Package size={18} className="text-blue-500" />
                    Menu Performance (menu_items.csv)
                  </h3>
                  <p className="text-xs text-gray-600 mb-3">Expected columns:</p>
                  <pre className="bg-gray-100 p-2 rounded text-xs mb-3 overflow-x-auto">
{`item,category,order_count,revenue,avg_price
Margherita Pizza,Pizza,342,5130.00,15.00
Pepperoni Pizza,Pizza,456,7752.00,17.00`}
                  </pre>
                  <input
                    type="file"
                    accept=".csv"
                    onChange={(e) => handleFileUpload(e, 'menu')}
                    className="w-full text-sm mb-2"
                  />
                  {uploadedFiles.menu && (
                    <p className="text-xs text-green-600 flex items-center gap-1">
                      ✓ {uploadedFiles.menu}
                    </p>
                  )}
                </div>

                {/* Inventory Upload */}
                <div className="border border-gray-300 rounded-lg p-4">
                  <h3 className="font-semibold text-gray-900 mb-2 flex items-center gap-2">
                    <AlertCircle size={18} className="text-yellow-500" />
                    Inventory Levels (inventory.csv)
                  </h3>
                  <p className="text-xs text-gray-600 mb-3">Expected columns:</p>
                  <pre className="bg-gray-100 p-2 rounded text-xs mb-3 overflow-x-auto">
{`item,stock,reorder_level,status,unit_cost,last_ordered
Flour (lbs),450,200,good,0.85,2024-11-05
Yeast (oz),85,100,low,0.12,2024-11-08`}
                  </pre>
                  <input
                    type="file"
                    accept=".csv"
                    onChange={(e) => handleFileUpload(e, 'inventory')}
                    className="w-full text-sm mb-2"
                  />
                  {uploadedFiles.inventory && (
                    <p className="text-xs text-green-600 flex items-center gap-1">
                      ✓ {uploadedFiles.inventory}
                    </p>
                  )}
                </div>

                {/* Reviews Upload */}
                <div className="border border-gray-300 rounded-lg p-4">
                  <h3 className="font-semibold text-gray-900 mb-2 flex items-center gap-2">
                    <Star size={18} className="text-purple-500" />
                    Customer Reviews (reviews.csv)
                  </h3>
                  <p className="text-xs text-gray-600 mb-3">Expected columns:</p>
                  <pre className="bg-gray-100 p-2 rounded text-xs mb-3 overflow-x-auto">
{`date,rating,text,sentiment,category,order_guid
2024-11-10,5,Amazing pizza!,positive,food_quality,ORD-1234
2024-11-10,2,Delivery too slow,negative,delivery,ORD-1235`}
                  </pre>
                  <input
                    type="file"
                    accept=".csv"
                    onChange={(e) => handleFileUpload(e, 'reviews')}
                    className="w-full text-sm mb-2"
                  />
                  {uploadedFiles.reviews && (
                    <p className="text-xs text-green-600 flex items-center gap-1">
                      ✓ {uploadedFiles.reviews}
                    </p>
                  )}
                </div>
              </div>

              <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-6">
                <p className="text-sm text-blue-900 mb-2"><strong>Note:</strong> CSV Format Tips</p>
                <ul className="text-xs text-blue-800 space-y-1 ml-4">
                  <li>• Column names can use underscores or camelCase (both supported)</li>
                  <li>• Dates should be in YYYY-MM-DD format</li>
                  <li>• Numbers should not contain currency symbols or commas</li>
                  <li>• Status values: 'good', 'low', or 'critical'</li>
                  <li>• Sentiment values: 'positive', 'neutral', or 'negative'</li>
                </ul>
              </div>

              <div className="flex gap-3">
                <button
                  onClick={() => {
                    setShowUploadModal(false);
                    setUploadedFiles({ sales: null, menu: null, inventory: null, reviews: null });
                  }}
                  className="flex-1 px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50"
                >
                  Cancel
                </button>
                <button
                  onClick={() => {
                    setSalesData(generateSampleSalesData());
                    setMenuPerformance(generateMenuPerformance());
                    setInventoryData(generateInventoryData());
                    setReviewData(generateReviewData());
                    setDataSource('sample');
                    setUploadedFiles({ sales: null, menu: null, inventory: null, reviews: null });
                    setShowUploadModal(false);
                    setLastUpdated(new Date());
                  }}
                  className="flex-1 px-4 py-2 bg-gray-500 text-white rounded-lg hover:bg-gray-600"
                >
                  Reset to Sample Data
                </button>
                <button
                  onClick={() => setShowUploadModal(false)}
                  className="flex-1 px-4 py-2 bg-orange-500 text-white rounded-lg hover:bg-orange-600"
                >
                  Done
                </button>
              </div>
            </div>
          </div>
        )}

        {/* Tab Content */}
        {activeTab === 'overview' && (
          <div className="space-y-6">
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="bg-white rounded-lg shadow-md p-6">
                <h3 className="text-xl font-semibold text-gray-900 mb-4">Revenue Trend (Last 14 Days)</h3>
                <ResponsiveContainer width="100%" height={250}>
                  <AreaChart data={salesData.slice(-14)}>
                    <defs>
                      <linearGradient id="colorRevenue" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#f97316" stopOpacity={0.8}/>
                        <stop offset="95%" stopColor="#f97316" stopOpacity={0}/>
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="date" tick={{fontSize: 11}} />
                    <YAxis />
                    <Tooltip />
                    <Area type="monotone" dataKey="revenue" stroke="#f97316" fillOpacity={1} fill="url(#colorRevenue)" />
                  </AreaChart>
                </ResponsiveContainer>
              </div>

              <div className="bg-white rounded-lg shadow-md p-6">
                <h3 className="text-xl font-semibold text-gray-900 mb-4">Order Type Distribution</h3>
                <ResponsiveContainer width="100%" height={250}>
                  <PieChart>
                    <Pie
                      data={orderTypeData}
                      cx="50%"
                      cy="50%"
                      labelLine={false}
                      label={({name, percent}) => `${name} ${(percent * 100).toFixed(0)}%`}
                      outerRadius={80}
                      fill="#8884d8"
                      dataKey="value"
                    >
                      {orderTypeData.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={entry.color} />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="bg-white rounded-lg shadow-md p-6">
              <h3 className="text-xl font-semibold text-gray-900 mb-4">Peak Hours Analysis</h3>
              <ResponsiveContainer width="100%" height={250}>
                <BarChart data={peakHours}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="hour" />
                  <YAxis />
                  <Tooltip />
                  <Bar dataKey="orders" fill="#f97316" radius={[8, 8, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="bg-gradient-to-br from-orange-500 to-orange-600 rounded-lg shadow-md p-6 text-white">
                <Clock className="mb-2" size={32} />
                <p className="text-sm opacity-90">Avg Prep Time</p>
                <p className="text-3xl font-bold">18 min</p>
              </div>
              <div className="bg-gradient-to-br from-blue-500 to-blue-600 rounded-lg shadow-md p-6 text-white">
                <Users className="mb-2" size={32} />
                <p className="text-sm opacity-90">Active Customers</p>
                <p className="text-3xl font-bold">2,847</p>
              </div>
              <div className="bg-gradient-to-br from-green-500 to-green-600 rounded-lg shadow-md p-6 text-white">
                <TrendingUp className="mb-2" size={32} />
                <p className="text-sm opacity-90">Growth Rate</p>
                <p className="text-3xl font-bold">+12.5%</p>
              </div>
            </div>
          </div>
        )}

        {activeTab === 'sales' && (
          <div className="space-y-6">
            <div className="bg-white rounded-lg shadow-md p-6">
              <h3 className="text-xl font-semibold text-gray-900 mb-4">Revenue & Orders Trend (Last 30 Days)</h3>
              <ResponsiveContainer width="100%" height={300}>
                <LineChart data={salesData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="date" tick={{fontSize: 11}} />
                  <YAxis yAxisId="left" />
                  <YAxis yAxisId="right" orientation="right" />
                  <Tooltip />
                  <Legend />
                  <Line yAxisId="left" type="monotone" dataKey="revenue" stroke="#f97316" strokeWidth={2} name="Revenue ($)" />
                  <Line yAxisId="right" type="monotone" dataKey="orders" stroke="#3b82f6" strokeWidth={2} name="Orders" />
                </LineChart>
              </ResponsiveContainer>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="bg-white rounded-lg shadow-md p-6">
                <h3 className="text-xl font-semibold text-gray-900 mb-4">Daily Average Order Value</h3>
                <ResponsiveContainer width="100%" height={250}>
                  <BarChart data={salesData.slice(-14)}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="date" tick={{fontSize: 11}} />
                    <YAxis />
                    <Tooltip />
                    <Bar dataKey="avgOrderValue" fill="#22c55e" radius={[8, 8, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>

              <div className="bg-white rounded-lg shadow-md p-6">
                <h3 className="text-xl font-semibold text-gray-900 mb-4">Tips & Discounts</h3>
                <ResponsiveContainer width="100%" height={250}>
                  <LineChart data={salesData.slice(-14)}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="date" tick={{fontSize: 11}} />
                    <YAxis />
                    <Tooltip />
                    <Legend />
                    <Line type="monotone" dataKey="tips" stroke="#22c55e" strokeWidth={2} name="Tips ($)" />
                    <Line type="monotone" dataKey="discounts" stroke="#ef4444" strokeWidth={2} name="Discounts ($)" />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        )}

        {activeTab === 'menu' && (
          <div className="space-y-6">
            <div className="bg-white rounded-lg shadow-md p-6">
              <h3 className="text-xl font-semibold text-gray-900 mb-4">Top Performing Menu Items</h3>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b-2 border-gray-200">
                      <th className="text-left py-3 px-4 font-semibold text-gray-700">Item</th>
                      <th className="text-left py-3 px-4 font-semibold text-gray-700">Category</th>
                      <th className="text-left py-3 px-4 font-semibold text-gray-700">Orders</th>
                      <th className="text-left py-3 px-4 font-semibold text-gray-700">Revenue</th>
                      <th className="text-left py-3 px-4 font-semibold text-gray-700">Avg Price</th>
                    </tr>
                  </thead>
                  <tbody>
                    {menuPerformance.sort((a, b) => b.revenue - a.revenue).map((item, idx) => (
                      <tr key={idx} className="border-b border-gray-100 hover:bg-gray-50">
                        <td className="py-3 px-4 font-medium">{item.item}</td>
                        <td className="py-3 px-4">
                          <span className="px-2 py-1 bg-orange-100 text-orange-800 rounded-full text-xs">
                            {item.category}
                          </span>
                        </td>
                        <td className="py-3 px-4">{item.orderCount}</td>
                        <td className="py-3 px-4 font-medium">${item.revenue.toLocaleString()}</td>
                        <td className="py-3 px-4">${item.avgPrice.toFixed(2)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="bg-white rounded-lg shadow-md p-6">
              <h3 className="text-xl font-semibold text-gray-900 mb-4">Revenue by Menu Item</h3>
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={menuPerformance.sort((a, b) => b.revenue - a.revenue)} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis type="number" />
                  <YAxis dataKey="item" type="category" width={150} tick={{fontSize: 12}} />
                  <Tooltip />
                  <Bar dataKey="revenue" fill="#f97316" radius={[0, 8, 8, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}

        {activeTab === 'inventory' && (
          <div className="bg-white rounded-lg shadow-md p-6">
            <h3 className="text-xl font-semibold text-gray-900 mb-4">Current Inventory Status</h3>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b-2 border-gray-200">
                    <th className="text-left py-3 px-4 font-semibold text-gray-700">Item</th>
                    <th className="text-left py-3 px-4 font-semibold text-gray-700">Current Stock</th>
                    <th className="text-left py-3 px-4 font-semibold text-gray-700">Reorder Level</th>
                    <th className="text-left py-3 px-4 font-semibold text-gray-700">Unit Cost</th>
                    <th className="text-left py-3 px-4 font-semibold text-gray-700">Last Ordered</th>
                    <th className="text-left py-3 px-4 font-semibold text-gray-700">Status</th>
                  </tr>
                </thead>
                <tbody>
                  {inventoryData.map((item, idx) => (
                    <tr key={idx} className="border-b border-gray-100 hover:bg-gray-50">
                      <td className="py-3 px-4 font-medium">{item.item}</td>
                      <td className="py-3 px-4">{item.stock}</td>
                      <td className="py-3 px-4">{item.reorderLevel}</td>
                      <td className="py-3 px-4">${item.unitCost.toFixed(2)}</td>
                      <td className="py-3 px-4 text-sm text-gray-600">{item.lastOrdered}</td>
                      <td className="py-3 px-4">
                        <span className={`inline-flex items-center px-3 py-1 rounded-full text-sm font-medium ${
                          item.status === 'good' ? 'bg-green-100 text-green-800' :
                          item.status === 'low' ? 'bg-yellow-100 text-yellow-800' :
                          'bg-red-100 text-red-800'
                        }`}>
                          {item.status === 'critical' && <AlertCircle size={14} className="mr-1" />}
                          {item.status.charAt(0).toUpperCase() + item.status.slice(1)}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            
            <div className="mt-6 p-4 bg-red-50 border-l-4 border-red-500 rounded">
              <div className="flex items-center">
                <AlertCircle className="text-red-500 mr-2" size={20} />
                <p className="text-red-800 font-medium">
                  {inventoryData.filter(i => i.status === 'critical' || i.status === 'low').length} items need attention
                </p>
              </div>
            </div>
          </div>
        )}

        {activeTab === 'reviews' && (
          <div className="space-y-6">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="bg-white rounded-lg shadow-md p-6">
                <h3 className="text-xl font-semibold text-gray-900 mb-4">Sentiment Distribution</h3>
                <ResponsiveContainer width="100%" height={250}>
                  <PieChart>
                    <Pie
                      data={sentimentData}
                      cx="50%"
                      cy="50%"
                      labelLine={false}
                      label={({name, percent}) => `${name} ${(percent * 100).toFixed(0)}%`}
                      outerRadius={80}
                      fill="#8884d8"
                      dataKey="value"
                    >
                      {sentimentData.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={entry.color} />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              </div>

              <div className="bg-white rounded-lg shadow-md p-6">
                <h3 className="text-xl font-semibold text-gray-900 mb-4">Review Categories</h3>
                <ResponsiveContainer width="100%" height={250}>
                  <BarChart data={categoryData}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="name" tick={{fontSize: 11}} angle={-45} textAnchor="end" height={80} />
                    <YAxis />
                    <Tooltip />
                    <Bar dataKey="value" fill="#f97316" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="bg-white rounded-lg shadow-md p-6">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-xl font-semibold text-gray-900">Recent Reviews</h3>
                <select
                  value={selectedSentiment}
                  onChange={(e) => setSelectedSentiment(e.target.value)}
                  className="px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-orange-500"
                >
                  <option value="all">All Sentiments</option>
                  <option value="positive">Positive Only</option>
                  <option value="neutral">Neutral Only</option>
                  <option value="negative">Negative Only</option>
                </select>
              </div>

              <div className="space-y-4">
                {filteredReviews.map((review) => (
                  <div key={review.id} className="border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow">
                    <div className="flex items-start justify-between mb-2">
                      <div className="flex items-center">
                        <div className="flex text-yellow-400 mr-2">
                          {[...Array(5)].map((_, i) => (
                            <Star key={i} size={16} fill={i < review.rating ? 'currentColor' : 'none'} />
                          ))}
                        </div>
                        <span className="text-sm text-gray-600">{review.date}</span>
                      </div>
                      <div className="flex items-center space-x-2">
                        <span className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${
                          review.sentiment === 'positive' ? 'bg-green-100 text-green-800' :
                          review.sentiment === 'neutral' ? 'bg-yellow-100 text-yellow-800' :
                          'bg-red-100 text-red-800'
                        }`}>
                          {review.sentiment === 'positive' ? <ThumbsUp size={12} className="mr-1" /> :
                           review.sentiment === 'negative' ? <ThumbsDown size={12} className="mr-1" /> : null}
                          {review.sentiment}
                        </span>
                        <span className="px-2 py-1 bg-gray-100 text-gray-700 rounded-full text-xs">
                          {review.category.replace('_', ' ')}
                        </span>
                      </div>
                    </div>
                    <p className="text-gray-700">{review.text}</p>
                    <p className="text-xs text-gray-500 mt-2">Order: {review.orderGuid}</p>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* Data Source Info */}
        <div className="mt-8 bg-blue-50 border border-blue-200 rounded-lg p-4">
          <div className="flex items-start gap-3">
            <Database className="text-blue-600 mt-1" size={20} />
            <div>
              <p className="font-medium text-blue-900 mb-1">Data Source: {dataSource === 'sample' ? 'Sample Data' : 'Uploaded Data'}</p>
              <p className="text-sm text-blue-800">
                This prototype uses {dataSource === 'sample' ? 'realistic sample' : 'your uploaded'} data. In production, this dashboard will connect to:
              </p>
              <ul className="text-sm text-blue-800 mt-2 space-y-1 ml-4">
                <li>• <strong>Toast POS API</strong> - Real-time order, payment, and menu data</li>
                <li>• <strong>Google BigQuery</strong> - Data warehouse for analytics and reporting</li>
                <li>• <strong>ETL Pipeline</strong> - Automated data extraction and transformation</li>
              </ul>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default DoughZoneDashboard;