'use client'
import { useEffect, useState } from 'react'
import { supabase } from '@/lib/supabase'
import { Package, Search, Plus } from 'lucide-react'

export default function ProductsPage() {
  const [products, setProducts] = useState<any[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    loadProducts()
  }, [])

  async function loadProducts() {
    setLoading(true)
    const { data } = await supabase.from('products').select('*').order('created_at', { ascending: false })
    if (data) setProducts(data)
    setLoading(false)
  }

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      {/* Header */}
      <div className="flex justify-between items-center mb-8">
        <div>
            <h1 className="text-3xl font-bold text-gray-800 flex items-center gap-2">
                <Package className="text-green-600" /> Catálogo de Produtos
            </h1>
            <p className="text-gray-500">Gerencie o estoque oficial da revenda</p>
        </div>
        <button className="bg-green-600 text-white px-4 py-2 rounded-lg flex items-center gap-2 hover:bg-green-700 transition">
            <Plus size={20} /> Novo Produto
        </button>
      </div>

      {/* Lista */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
        <table className="w-full text-left">
            <thead className="bg-gray-50 text-gray-500 text-xs uppercase border-b">
                <tr>
                    <th className="px-6 py-4">Nome do Produto</th>
                    <th className="px-6 py-4">SKU</th>
                    <th className="px-6 py-4">Preço Atual</th>
                    <th className="px-6 py-4">Estoque Mínimo</th>
                    <th className="px-6 py-4">Entrada</th>
                </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
                {products.map((p) => (
                    <tr key={p.id} className="hover:bg-gray-50 transition">
                        <td className="px-6 py-4 font-medium text-gray-900">{p.name}</td>
                        <td className="px-6 py-4 text-gray-500 text-sm font-mono">{p.sku}</td>
                        <td className="px-6 py-4 text-green-600 font-bold">R$ {p.current_price?.toFixed(2)}</td>
                        <td className="px-6 py-4 text-gray-600">
                            <span className="bg-gray-100 px-2 py-1 rounded text-xs">{p.min_stock_level} un</span>
                        </td>
                        <td className="px-6 py-4 text-gray-400 text-sm">
                            {new Date(p.created_at).toLocaleDateString('pt-BR')}
                        </td>
                    </tr>
                ))}
            </tbody>
        </table>
        {products.length === 0 && !loading && (
            <div className="p-8 text-center text-gray-400">Nenhum produto encontrado.</div>
        )}
      </div>
    </div>
  )
}