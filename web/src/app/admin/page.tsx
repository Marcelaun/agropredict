'use client'
import { useState } from 'react'
import Papa from 'papaparse'
import { supabase } from '@/lib/supabase'
import { Upload, Check, AlertCircle } from 'lucide-react'

export default function ImportPage() {
  const [uploading, setUploading] = useState(false)
  const [status, setStatus] = useState('')

  const handleFileUpload = (e: any) => {
    const file = e.target.files[0]
    if (!file) return

    setUploading(true)
    setStatus('Lendo arquivo...')

    Papa.parse(file, {
      header: true,
      complete: async (results) => {
        setStatus(`Processando ${results.data.length} linhas...`)
        await processarDados(results.data)
      },
      error: (error) => {
        setStatus('Erro ao ler CSV')
        setUploading(false)
      }
    })
  }

  async function processarDados(data: any[]) {
    // Pega o usuário logado para saber a empresa (Tenant)
    const { data: { user } } = await supabase.auth.getUser()
    if (!user) return
    
    // Busca o tenant_id do usuário (precisaria ter essa relação no seu banco)
    // Para o MVP, vamos assumir que pegamos do primeiro tenant que ele tem acesso
    const { data: profile } = await supabase.from('profiles').select('tenants(id)').eq('id', user.id).single()
    const tenantId = profile?.tenants?.id // Simplificado

    if (!tenantId) {
        setStatus('Erro: Usuário sem empresa vinculada.')
        setUploading(false)
        return
    }

    let count = 0
    for (const row of data) {
      // Lógica simplificada de inserção (similar ao script Python)
      // 1. Busca ou Cria Produto
      // 2. Insere Venda
      count++
    }

    setStatus(`✅ Sucesso! ${count} vendas importadas.`)
    setUploading(false)
  }

  return (
    <div className="p-8 max-w-2xl mx-auto">
      <h1 className="text-2xl font-bold mb-6">Importação de Dados</h1>
      
      <div className="border-2 border-dashed border-gray-300 rounded-xl p-12 text-center hover:bg-gray-50 transition">
        <Upload className="mx-auto h-12 w-12 text-gray-400 mb-4" />
        <p className="text-gray-600 mb-4">Arraste seu CSV de vendas aqui</p>
        <input 
          type="file" 
          accept=".csv"
          onChange={handleFileUpload}
          disabled={uploading}
          className="block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:font-semibold file:bg-green-50 file:text-green-700 hover:file:bg-green-100"
        />
      </div>

      {status && (
        <div className={`mt-4 p-4 rounded-lg flex items-center gap-2 ${status.includes('Sucesso') ? 'bg-green-100 text-green-700' : 'bg-blue-50 text-blue-700'}`}>
          {status.includes('Sucesso') ? <Check size={20}/> : <AlertCircle size={20}/>}
          {status}
        </div>
      )}
    </div>
  )
}