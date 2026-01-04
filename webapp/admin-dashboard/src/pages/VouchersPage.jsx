import { useState, useEffect } from 'react';
import Sidebar from '../components/Sidebar';
import { vouchersAPI } from '../services/api';
import { format } from 'date-fns';

const VouchersPage = () => {
  const [vouchers, setVouchers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showModal, setShowModal] = useState(false);
  const [editingVoucher, setEditingVoucher] = useState(null);
  const [formData, setFormData] = useState({
    code: '',
    voucher_type: 'time',
    time_credit_minutes: '',
    discount_percentage: '',
    discount_amount: '',
    max_uses: 1,
    valid_from: format(new Date(), 'yyyy-MM-dd'),
    valid_until: '',
    description: '',
    is_active: true,
  });

  useEffect(() => {
    loadVouchers();
  }, []);

  const loadVouchers = async () => {
    try {
      setLoading(true);
      setError('');

      const result = await vouchersAPI.getAll();

      if (result.data.success) {
        setVouchers(result.data.data || result.data.vouchers || []);
      } else {
        setError('Vouchers feature not available on local device');
      }
    } catch (err) {
      setError('Vouchers feature not available on local device. ' + (err.response?.status === 404 ? 'This feature may not be implemented yet.' : ''));
      console.error('Vouchers error:', err);
    } finally {
      setLoading(false);
    }
  };

  const generateCode = () => {
    const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789';
    let code = '';
    for (let i = 0; i < 8; i++) {
      code += chars.charAt(Math.floor(Math.random() * chars.length));
    }
    return code;
  };

  const handleOpenModal = (voucher = null) => {
    if (voucher) {
      setEditingVoucher(voucher);
      setFormData({
        code: voucher.code,
        voucher_type: voucher.voucher_type,
        time_credit_minutes: voucher.time_credit_minutes || '',
        discount_percentage: voucher.discount_percentage || '',
        discount_amount: voucher.discount_amount || '',
        max_uses: voucher.max_uses,
        valid_from: voucher.valid_from ? format(new Date(voucher.valid_from), 'yyyy-MM-dd') : '',
        valid_until: voucher.valid_until ? format(new Date(voucher.valid_until), 'yyyy-MM-dd') : '',
        description: voucher.description || '',
        is_active: voucher.is_active,
      });
    } else {
      setEditingVoucher(null);
      setFormData({
        code: generateCode(),
        voucher_type: 'time',
        time_credit_minutes: '',
        discount_percentage: '',
        discount_amount: '',
        max_uses: 1,
        valid_from: format(new Date(), 'yyyy-MM-dd'),
        valid_until: '',
        description: '',
        is_active: true,
      });
    }
    setShowModal(true);
  };

  const handleCloseModal = () => {
    setShowModal(false);
    setEditingVoucher(null);
  };

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target;
    setFormData({
      ...formData,
      [name]: type === 'checkbox' ? checked : value,
    });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      const data = {
        ...formData,
        time_credit_minutes: formData.time_credit_minutes ? parseInt(formData.time_credit_minutes) : null,
        discount_percentage: formData.discount_percentage ? parseInt(formData.discount_percentage) : null,
        discount_amount: formData.discount_amount ? parseFloat(formData.discount_amount) : null,
        max_uses: parseInt(formData.max_uses),
        valid_until: formData.valid_until || null,
      };

      let result;
      if (editingVoucher) {
        result = await cloudFunctions.updateVoucher({
          voucherId: editingVoucher.id,
          ...data
        });
      } else {
        result = await cloudFunctions.createVoucher(data);
      }

      if (result.data.success) {
        handleCloseModal();
        loadVouchers();
      } else {
        alert('Failed to save voucher');
      }
    } catch (err) {
      alert('Failed to save voucher: ' + (err.message || 'Unknown error'));
      console.error('Save error:', err);
    }
  };

  const handleDelete = async (voucherId) => {
    if (!confirm('Are you sure you want to delete this voucher?')) return;

    try {
      const result = await cloudFunctions.deleteVoucher({ voucherId });

      if (result.data.success) {
        loadVouchers();
      } else {
        alert('Failed to delete voucher');
      }
    } catch (err) {
      alert('Failed to delete voucher');
      console.error('Delete error:', err);
    }
  };

  return (
    <div className="flex h-screen bg-gray-50">
      <Sidebar />
      <div className="flex-1 overflow-auto">
        <div className="p-8">
          {/* Header */}
          <div className="flex items-center justify-between mb-8">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">Vouchers</h1>
              <p className="text-gray-600 mt-1">Manage promotional codes and discounts</p>
            </div>
            <button
              onClick={() => handleOpenModal()}
              className="px-6 py-3 bg-blue-600 hover:bg-blue-700 text-white font-semibold rounded-lg transition-colors"
            >
              + Create Voucher
            </button>
          </div>

          {error && (
            <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-lg">
              <p className="text-red-600">{error}</p>
            </div>
          )}

          {/* Vouchers Table */}
          <div className="bg-white rounded-lg shadow-md overflow-hidden">
            <div className="overflow-x-auto">
              <table className="min-w-full">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="text-left py-3 px-4 text-sm font-semibold text-gray-700">Code</th>
                    <th className="text-left py-3 px-4 text-sm font-semibold text-gray-700">Type</th>
                    <th className="text-left py-3 px-4 text-sm font-semibold text-gray-700">Value</th>
                    <th className="text-left py-3 px-4 text-sm font-semibold text-gray-700">Uses</th>
                    <th className="text-left py-3 px-4 text-sm font-semibold text-gray-700">Valid Until</th>
                    <th className="text-left py-3 px-4 text-sm font-semibold text-gray-700">Status</th>
                    <th className="text-left py-3 px-4 text-sm font-semibold text-gray-700">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {loading ? (
                    <tr>
                      <td colSpan="7" className="py-8 text-center text-gray-500">
                        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto"></div>
                        <p className="mt-2">Loading vouchers...</p>
                      </td>
                    </tr>
                  ) : vouchers.length === 0 ? (
                    <tr>
                      <td colSpan="7" className="py-8 text-center text-gray-500">
                        No vouchers found
                      </td>
                    </tr>
                  ) : (
                    vouchers.map((voucher) => (
                      <tr key={voucher.id} className="border-b border-gray-100 hover:bg-gray-50">
                        <td className="py-3 px-4">
                          <span className="font-mono font-bold text-blue-600">{voucher.code}</span>
                        </td>
                        <td className="py-3 px-4">
                          <span className="capitalize text-sm text-gray-700">{voucher.voucher_type}</span>
                        </td>
                        <td className="py-3 px-4 text-sm text-gray-900">
                          {voucher.voucher_type === 'time' && `${voucher.time_credit_minutes} min`}
                          {voucher.voucher_type === 'discount' && voucher.discount_percentage && `${voucher.discount_percentage}%`}
                          {voucher.voucher_type === 'discount' && voucher.discount_amount && `₱${voucher.discount_amount}`}
                        </td>
                        <td className="py-3 px-4 text-sm text-gray-600">
                          {voucher.current_uses} / {voucher.max_uses}
                        </td>
                        <td className="py-3 px-4 text-sm text-gray-600">
                          {voucher.valid_until ? format(new Date(voucher.valid_until), 'MMM dd, yyyy') : 'No expiry'}
                        </td>
                        <td className="py-3 px-4">
                          <span
                            className={`inline-flex px-2 py-1 text-xs font-medium rounded-full ${
                              voucher.is_valid
                                ? 'bg-green-100 text-green-800'
                                : 'bg-red-100 text-red-800'
                            }`}
                          >
                            {voucher.is_valid ? 'Valid' : 'Invalid'}
                          </span>
                        </td>
                        <td className="py-3 px-4">
                          <div className="flex gap-2">
                            <button
                              onClick={() => handleOpenModal(voucher)}
                              className="text-sm text-blue-600 hover:text-blue-700 font-medium"
                            >
                              Edit
                            </button>
                            <button
                              onClick={() => handleDelete(voucher.id)}
                              className="text-sm text-red-600 hover:text-red-700 font-medium"
                            >
                              Delete
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>

      {/* Modal */}
      {showModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-lg shadow-xl max-w-lg w-full max-h-[90vh] overflow-y-auto">
            <div className="p-6">
              <h2 className="text-2xl font-bold text-gray-900 mb-6">
                {editingVoucher ? 'Edit Voucher' : 'Create Voucher'}
              </h2>

              <form onSubmit={handleSubmit} className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Voucher Code</label>
                  <div className="flex gap-2">
                    <input
                      type="text"
                      name="code"
                      value={formData.code}
                      onChange={handleChange}
                      required
                      className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent font-mono"
                      placeholder="ABCD1234"
                      disabled={!!editingVoucher}
                    />
                    {!editingVoucher && (
                      <button
                        type="button"
                        onClick={() => setFormData({ ...formData, code: generateCode() })}
                        className="px-4 py-2 bg-gray-100 hover:bg-gray-200 rounded-lg text-sm font-medium"
                      >
                        Generate
                      </button>
                    )}
                  </div>
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Voucher Type</label>
                  <select
                    name="voucher_type"
                    value={formData.voucher_type}
                    onChange={handleChange}
                    className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  >
                    <option value="time">Time Credit</option>
                    <option value="discount">Discount</option>
                  </select>
                </div>

                {formData.voucher_type === 'time' && (
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      Time Credit (minutes)
                    </label>
                    <input
                      type="number"
                      name="time_credit_minutes"
                      value={formData.time_credit_minutes}
                      onChange={handleChange}
                      required={formData.voucher_type === 'time'}
                      className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                      placeholder="60"
                    />
                  </div>
                )}

                {formData.voucher_type === 'discount' && (
                  <>
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">
                        Discount Percentage (%)
                      </label>
                      <input
                        type="number"
                        name="discount_percentage"
                        value={formData.discount_percentage}
                        onChange={handleChange}
                        min="0"
                        max="100"
                        className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                        placeholder="20"
                      />
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">
                        OR Fixed Discount Amount (₱)
                      </label>
                      <input
                        type="number"
                        name="discount_amount"
                        value={formData.discount_amount}
                        onChange={handleChange}
                        step="0.01"
                        className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                        placeholder="10.00"
                      />
                    </div>
                  </>
                )}

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Maximum Uses</label>
                  <input
                    type="number"
                    name="max_uses"
                    value={formData.max_uses}
                    onChange={handleChange}
                    required
                    min="1"
                    className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    placeholder="1"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Valid Until (Optional)</label>
                  <input
                    type="date"
                    name="valid_until"
                    value={formData.valid_until}
                    onChange={handleChange}
                    className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Description</label>
                  <textarea
                    name="description"
                    value={formData.description}
                    onChange={handleChange}
                    rows="3"
                    className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    placeholder="Brief description"
                  />
                </div>

                <div className="flex items-center">
                  <input
                    type="checkbox"
                    id="is_active"
                    name="is_active"
                    checked={formData.is_active}
                    onChange={handleChange}
                    className="w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
                  />
                  <label htmlFor="is_active" className="ml-2 text-sm font-medium text-gray-700">
                    Active
                  </label>
                </div>

                <div className="flex gap-3 pt-4">
                  <button
                    type="button"
                    onClick={handleCloseModal}
                    className="flex-1 px-4 py-2 border border-gray-300 text-gray-700 font-medium rounded-lg hover:bg-gray-50 transition-colors"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    className="flex-1 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white font-medium rounded-lg transition-colors"
                  >
                    {editingVoucher ? 'Update' : 'Create'}
                  </button>
                </div>
              </form>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default VouchersPage;
