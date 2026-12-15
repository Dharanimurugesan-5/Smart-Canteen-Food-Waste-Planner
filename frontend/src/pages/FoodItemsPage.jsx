import React, { useEffect, useState } from "react";
import { Edit2, Plus, Trash2, UtensilsCrossed, X } from "lucide-react";
import { apiRequest } from "../api/client";
import { useToast } from "../context/ToastContext";

const INITIAL_FORM = {
  item_code: "",
  item_name: "",
  category: "Main Meal",
  unit_cost: "",
  selling_price: "",
  price_band: "Standard",
  perishability: "Medium",
  shelf_life_hours: 5,
};

export default function FoodItemsPage() {
  const { addToast } = useToast();
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [form, setForm] = useState(INITIAL_FORM);
  const [editingId, setEditingId] = useState(null);
  const [showModal, setShowModal] = useState(false);

  const loadItems = async () => {
    setLoading(true);
    try {
      const res = await apiRequest("/food-items");
      setItems(res.items || []);
    } catch (err) {
      addToast(err.message, "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadItems();
  }, []);

  const openCreate = () => {
    setEditingId(null);
    setForm(INITIAL_FORM);
    setShowModal(true);
  };

  const openEdit = (item) => {
    setEditingId(item.id);
    setForm({
      item_code: item.item_code,
      item_name: item.item_name,
      category: item.category,
      unit_cost: item.unit_cost,
      selling_price: item.selling_price,
      price_band: item.price_band,
      perishability: item.perishability,
      shelf_life_hours: item.shelf_life_hours,
    });
    setShowModal(true);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      const payload = {
        ...form,
        unit_cost: Number(form.unit_cost),
        selling_price: Number(form.selling_price),
        shelf_life_hours: Number(form.shelf_life_hours),
      };
      if (editingId) {
        await apiRequest(`/food-items/${editingId}`, {
          method: "PUT",
          body: JSON.stringify(payload),
        });
        addToast("Food item updated in MySQL.", "success");
      } else {
        await apiRequest("/food-items", {
          method: "POST",
          body: JSON.stringify(payload),
        });
        addToast("Food item added to MySQL.", "success");
      }
      setShowModal(false);
      await loadItems();
    } catch (err) {
      addToast(err.message, "error");
    }
  };

  const handleDelete = async (item) => {
    if (!window.confirm(`Delete ${item.item_name} (${item.item_code})?`)) return;
    try {
      await apiRequest(`/food-items/${item.id}`, { method: "DELETE" });
      addToast("Food item deleted.", "success");
      await loadItems();
    } catch (err) {
      addToast(err.message, "error");
    }
  };

  return (
    <div className="animate-panel space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-50">Food Item Management</h1>
          <p className="mt-1 text-sm text-slate-400">
            Manage menu items, unit costs, selling prices, perishability, and food-safety shelf-life limits.
          </p>
        </div>
        <button
          type="button"
          onClick={openCreate}
          className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-cyan-500 to-teal-500 px-4 py-2.5 text-sm font-semibold text-slate-950 shadow-lg shadow-cyan-500/20 hover:from-cyan-400 hover:to-teal-400"
        >
          <Plus className="h-4 w-4" aria-hidden="true" />
          Add Food Item
        </button>
      </div>

      <div className="rounded-2xl border border-slate-800 bg-[#0F172A]/90 p-5">
        {loading ? (
          <p className="py-8 text-center text-sm text-slate-400">Loading menu items...</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <caption className="sr-only">Food items master catalog</caption>
              <thead>
                <tr className="border-b border-slate-800 text-xs uppercase tracking-wider text-slate-400">
                  <th scope="col" className="pb-3 pr-4">Code</th>
                  <th scope="col" className="pb-3 pr-4">Name</th>
                  <th scope="col" className="pb-3 pr-4">Category</th>
                  <th scope="col" className="pb-3 pr-4">Unit Cost</th>
                  <th scope="col" className="pb-3 pr-4">Selling Price</th>
                  <th scope="col" className="pb-3 pr-4">Price Band</th>
                  <th scope="col" className="pb-3 pr-4">Perishability</th>
                  <th scope="col" className="pb-3 pr-4">Shelf Life</th>
                  <th scope="col" className="pb-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70 tabular-nums">
                {items.map((item) => (
                  <tr key={item.id} className="hover:bg-slate-800/30">
                    <td className="py-3.5 pr-4 font-mono text-xs text-cyan-300">{item.item_code}</td>
                    <td className="py-3.5 pr-4 font-medium text-slate-100">
                      <span className="inline-flex items-center gap-2">
                        <UtensilsCrossed className="h-3.5 w-3.5 text-teal-400" aria-hidden="true" />
                        {item.item_name}
                      </span>
                    </td>
                    <td className="py-3.5 pr-4 text-slate-300">{item.category}</td>
                    <td className="py-3.5 pr-4 text-slate-200">₹{item.unit_cost.toFixed(2)}</td>
                    <td className="py-3.5 pr-4 text-slate-200">₹{item.selling_price.toFixed(2)}</td>
                    <td className="py-3.5 pr-4">
                      <span className="rounded-full border border-slate-700 bg-slate-800 px-2.5 py-0.5 text-xs text-slate-200">
                        {item.price_band}
                      </span>
                    </td>
                    <td className="py-3.5 pr-4">
                      <span
                        className={`rounded-full border px-2.5 py-0.5 text-xs font-medium ${
                          item.perishability === "High"
                            ? "border-rose-500/30 bg-rose-500/10 text-rose-300"
                            : item.perishability === "Medium"
                              ? "border-amber-500/30 bg-amber-500/10 text-amber-300"
                              : "border-teal-500/30 bg-teal-500/10 text-teal-300"
                        }`}
                      >
                        {item.perishability}
                      </span>
                    </td>
                    <td className="py-3.5 pr-4 text-slate-300">{item.shelf_life_hours} hrs</td>
                    <td className="py-3.5 text-right">
                      <div className="inline-flex items-center gap-2">
                        <button
                          type="button"
                          onClick={() => openEdit(item)}
                          aria-label={`Edit ${item.item_name}`}
                          className="rounded-lg border border-slate-700 bg-slate-900 p-2 text-cyan-300 hover:border-cyan-500/50"
                        >
                          <Edit2 className="h-4 w-4" aria-hidden="true" />
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDelete(item)}
                          aria-label={`Delete ${item.item_name}`}
                          className="rounded-lg border border-slate-700 bg-slate-900 p-2 text-rose-400 hover:border-rose-500/50"
                        >
                          <Trash2 className="h-4 w-4" aria-hidden="true" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {showModal && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm"
          role="dialog"
          aria-modal="true"
          aria-labelledby="food-modal-title"
        >
          <div className="w-full max-w-lg rounded-2xl border border-slate-800 bg-[#0F172A] p-6 shadow-2xl">
            <div className="mb-4 flex items-center justify-between">
              <h2 id="food-modal-title" className="text-lg font-bold text-slate-50">
                {editingId ? "Edit Food Item" : "Add New Food Item"}
              </h2>
              <button
                type="button"
                onClick={() => setShowModal(false)}
                aria-label="Close dialog"
                className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800"
              >
                <X className="h-5 w-5" aria-hidden="true" />
              </button>
            </div>

            <form onSubmit={handleSubmit} className="grid gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="item_code" className="mb-1 block text-xs font-medium text-slate-300">
                  Item Code
                </label>
                <input
                  id="item_code"
                  required
                  value={form.item_code}
                  onChange={(e) => setForm({ ...form, item_code: e.target.value })}
                  placeholder="ITEM-06"
                  className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100"
                />
              </div>
              <div>
                <label htmlFor="category" className="mb-1 block text-xs font-medium text-slate-300">
                  Category
                </label>
                <input
                  id="category"
                  required
                  value={form.category}
                  onChange={(e) => setForm({ ...form, category: e.target.value })}
                  className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100"
                />
              </div>
              <div className="sm:col-span-2">
                <label htmlFor="item_name" className="mb-1 block text-xs font-medium text-slate-300">
                  Item Name
                </label>
                <input
                  id="item_name"
                  required
                  value={form.item_name}
                  onChange={(e) => setForm({ ...form, item_name: e.target.value })}
                  className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100"
                />
              </div>
              <div>
                <label htmlFor="unit_cost" className="mb-1 block text-xs font-medium text-slate-300">
                  Unit Cost (₹)
                </label>
                <input
                  id="unit_cost"
                  type="number"
                  step="0.01"
                  min="1"
                  required
                  value={form.unit_cost}
                  onChange={(e) => setForm({ ...form, unit_cost: e.target.value })}
                  className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100"
                />
              </div>
              <div>
                <label htmlFor="selling_price" className="mb-1 block text-xs font-medium text-slate-300">
                  Selling Price (₹)
                </label>
                <input
                  id="selling_price"
                  type="number"
                  step="0.01"
                  min="1"
                  required
                  value={form.selling_price}
                  onChange={(e) => setForm({ ...form, selling_price: e.target.value })}
                  className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100"
                />
              </div>
              <div>
                <label htmlFor="price_band" className="mb-1 block text-xs font-medium text-slate-300">
                  Price Band
                </label>
                <select
                  id="price_band"
                  value={form.price_band}
                  onChange={(e) => setForm({ ...form, price_band: e.target.value })}
                  className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100"
                >
                  <option value="Budget">Budget</option>
                  <option value="Standard">Standard</option>
                  <option value="Premium">Premium</option>
                </select>
              </div>
              <div>
                <label htmlFor="perishability" className="mb-1 block text-xs font-medium text-slate-300">
                  Perishability
                </label>
                <select
                  id="perishability"
                  value={form.perishability}
                  onChange={(e) => setForm({ ...form, perishability: e.target.value })}
                  className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100"
                >
                  <option value="High">High</option>
                  <option value="Medium">Medium</option>
                  <option value="Low">Low</option>
                </select>
              </div>
              <div className="sm:col-span-2">
                <label htmlFor="shelf_life_hours" className="mb-1 block text-xs font-medium text-slate-300">
                  Safe Shelf Life (Hours)
                </label>
                <input
                  id="shelf_life_hours"
                  type="number"
                  min="1"
                  max="72"
                  required
                  value={form.shelf_life_hours}
                  onChange={(e) => setForm({ ...form, shelf_life_hours: e.target.value })}
                  className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-100"
                />
              </div>

              <div className="mt-2 flex justify-end gap-3 sm:col-span-2">
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="rounded-xl border border-slate-700 bg-slate-900 px-4 py-2 text-sm font-medium text-slate-300 hover:bg-slate-800"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="rounded-xl bg-cyan-500 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-cyan-400"
                >
                  {editingId ? "Save Changes" : "Create Item"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
