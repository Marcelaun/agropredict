'use client'
import { useEffect, useState } from 'react'
import { supabase } from '@/lib/supabase'
import { Line } from 'react-chartjs-2'
import { useRouter } from 'next/navigation'
import { LogOut, User } from 'lucide-react'
import {
  Chart as ChartJS, CategoryScale, LinearScale, PointElement, LineElement, Title, Tooltip, Legend, Filler
} from 'chart.js'
import { 
  Activity, TrendingUp, AlertTriangle, CheckCircle, XCircle, 
  Smartphone, Thermometer, Pill, ShoppingCart, Sprout, ChevronDown, ChevronUp, Calendar, Clock
} from 'lucide-react'

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Title, Tooltip, Legend, Filler)

export default function Dashboard() {
  const router = useRouter()
  const [products, setProducts] = useState<any[]>([])
  const [userEmail, setUserEmail] = useState('') 
  const [selectedProductId, setSelectedProductId] = useState<string>('')
  const [salesData, setSalesData] = useState<any[]>([])
  const [predictionsData, setPredictionsData] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [predictionTotal, setPredictionTotal] = useState(0)
  const [alerts, setAlerts] = useState<any[]>([])
  const [recentScans, setRecentScans] = useState<any[]>([]) 
  const [currentTemp, setCurrentTemp] = useState<number | null>(null)
  const [expandedAlert, setExpandedAlert] = useState<string | null>(null)
  const [viewMode, setViewMode] = useState<'daily' | 'monthly'>('monthly')
  const [brand, setBrand] = useState({ name: 'AgroPredict', color: 'green', icon: <Sprout className="text-green-600" size={32} /> })

  useEffect(() => { checkSession() }, [])
  useEffect(() => { if (selectedProductId) loadDashboardData(selectedProductId) }, [selectedProductId])

  async function checkSession() {
    const { data: { session } } = await supabase.auth.getSession()
    if (!session) router.push('/login') 
    else {
        setUserEmail(session.user.email || '') 
        loadUserContext()
        loadProducts()
        fetchRecentScans()
        setupRealtime()
    }
  }

  function setupRealtime() {
    const channelSales = supabase.channel('realtime_sales')
        .on('postgres_changes', { event: 'INSERT', schema: 'public', table: 'vendas_detectadas' }, (payload) => {
            setRecentScans((prev) => [payload.new, ...prev])
            if (selectedProductId) loadDashboardData(selectedProductId); 
        }).subscribe()
    const channelIoT = supabase.channel('realtime_iot')
        .on('postgres_changes', { event: 'INSERT', schema: 'public', table: 'fridge_telemetry' }, (payload) => setCurrentTemp(payload.new.temperature)).subscribe()
    const channelProducts = supabase.channel('realtime_products')
        .on('postgres_changes', { event: 'UPDATE', schema: 'public', table: 'products' }, () => {
             if (selectedProductId) loadDashboardData(selectedProductId);
        }).subscribe()
    return () => { supabase.removeAllChannels() }
  }

  async function handleLogout() { await supabase.auth.signOut(); router.push('/login') }

  async function loadUserContext() {
    const { data: { user } } = await supabase.auth.getUser()
    if (!user) return
    const { data: profile } = await supabase.from('profiles').select('tenants(vertical)').eq('id', user.id).single()
    const tenant = profile?.tenants as any
    if (tenant) {
      if (tenant.vertical === 'pharma') setBrand({ name: 'PharmaPredict', color: 'blue', icon: <Pill className="text-blue-600" size={32} /> })
      else if (tenant.vertical === 'retail') setBrand({ name: 'MarketPredict', color: 'orange', icon: <ShoppingCart className="text-orange-600" size={32} /> })
    }
  }

  async function fetchRecentScans() {
    const { data } = await supabase.from('vendas_detectadas').select('*').order('created_at', { ascending: false }).limit(10) 
    if (data) setRecentScans(data)
  }

  async function loadProducts() {
    const { data } = await supabase.from('products').select('id, name').order('name')
    if (data && data.length > 0) {
        setProducts(data)
        if (!selectedProductId) setSelectedProductId(data[0].id) 
    }
  }

  async function loadDashboardData(productId: string) {
    if (!productId) return;
    setLoading(true)
    
    // 1. Sales History (mantém igual)
    const { data: history } = await supabase
      .from('sales_history')
      .select('sale_date, quantity')
      .eq('product_id', productId)
      .order('sale_date', { ascending: false })
      .limit(2000)
    if (history) setSalesData(history.reverse())

    // 2. Predictions - CORREÇÃO CRÍTICA
    // Buscar APENAS previsões recentes (últimos 6 meses de histórico + 4 meses de futuro)
    const sixMonthsAgo = new Date()
    sixMonthsAgo.setMonth(sixMonthsAgo.getMonth() - 6)
    const fourMonthsLater = new Date()
    fourMonthsLater.setMonth(fourMonthsLater.getMonth() + 4)
    
    const { data: predictions, error: predError } = await supabase
      .from('predictions')
      .select('predicted_date, suggested_quantity')
      .eq('product_id', productId)
      .gte('predicted_date', sixMonthsAgo.toISOString().split('T')[0]) // Filtro de data mínima
      .lte('predicted_date', fourMonthsLater.toISOString().split('T')[0]) // Filtro de data máxima
      .order('predicted_date', { ascending: true })
    
    if (predError) {
      console.error('Erro ao buscar previsões:', predError)
    }
    
    if (predictions) {
      console.log(`[DEBUG] Carregadas ${predictions.length} previsões para ${productId}`)
      console.log('[DEBUG] Primeira previsão:', predictions[0])
      console.log('[DEBUG] Última previsão:', predictions[predictions.length - 1])
      
      setPredictionsData(predictions)
      
      // Cálculo da demanda futura (próximos 30 dias)
      const today = new Date().toISOString().split('T')[0]
      const thirtyDaysLater = new Date()
      thirtyDaysLater.setDate(thirtyDaysLater.getDate() + 30)
      const thirtyDaysStr = thirtyDaysLater.toISOString().split('T')[0]
      
      const futureOnly = predictions.filter(p => 
        p.predicted_date >= today && p.predicted_date <= thirtyDaysStr
      )
      
      const total = futureOnly.reduce((acc, curr) => acc + curr.suggested_quantity, 0)
      console.log(`[DEBUG] Demanda 30 dias: ${total} unidades`)
      setPredictionTotal(total)
    }
    
    // 3. Alerts (mantém igual)
    const { data: rawAlerts } = await supabase
        .from('price_alerts')
        .select(`*, products (name, sku, current_price, last_restock_date, current_stock)`) 
        .eq('status', 'pending')
    if (rawAlerts) setAlerts(rawAlerts)
    
    setLoading(false)
}
  const generateChartData = () => {
    const today = new Date();
    today.setMinutes(today.getMinutes() - today.getTimezoneOffset());
    const todayStr = today.toISOString().split('T')[0];
    const currentMonthStr = todayStr.substring(0, 7);

    const labels = [];
    const histValues = [];
    const pastPredValues = [];
    const futurePredValues = [];

    const histMap = new Map(salesData.map(i => [i.sale_date.split('T')[0], i.quantity]));
    const predMap = new Map(predictionsData.map(i => [i.predicted_date.split('T')[0], i.suggested_quantity]));

    if (viewMode === 'monthly') {
        const histGrouped: any = {};
        salesData.forEach(i => { const m = i.sale_date.substring(0,7); histGrouped[m] = (histGrouped[m]||0) + i.quantity; });
        const predGrouped: any = {};
        predictionsData.forEach(i => { const m = i.predicted_date.substring(0,7); predGrouped[m] = (predGrouped[m]||0) + i.suggested_quantity; });

        const dateStart = new Date(today); dateStart.setMonth(today.getMonth() - 12);
        const dateEnd = new Date(today); dateEnd.setMonth(today.getMonth() + 6);
        
        const curr = new Date(dateStart);
        while(curr <= dateEnd) {
            const mStr = curr.toISOString().substring(0, 7);
            const [y, m] = mStr.split('-');
            const months = ["Jan","Fev","Mar","Abr","Mai","Jun","Jul","Ago","Set","Out","Nov","Dez"];
            labels.push(`${months[parseInt(m)-1]}/${y.slice(2)}`);

            histValues.push(histGrouped[mStr] || null);
            pastPredValues.push(mStr < currentMonthStr ? (predGrouped[mStr] || null) : null);
            futurePredValues.push(mStr >= currentMonthStr ? (predGrouped[mStr] || null) : null);

            curr.setMonth(curr.getMonth() + 1);
        }
        
        // Conectar linhas
        const lastRealIdx = histValues.findLastIndex(v => v !== null);
        const firstFutureIdx = futurePredValues.findIndex(v => v !== null);
        if (lastRealIdx !== -1 && firstFutureIdx !== -1) {
             if (firstFutureIdx > lastRealIdx) futurePredValues[lastRealIdx] = histValues[lastRealIdx]; 
             else if (firstFutureIdx === lastRealIdx) futurePredValues[lastRealIdx] = histValues[lastRealIdx];
        }

    } else {
        const dateStart = new Date(today); dateStart.setDate(today.getDate() - 7);
        const dateEnd = new Date(today); dateEnd.setDate(today.getDate() + 14);

        const curr = new Date(dateStart);
        while(curr <= dateEnd) {
            const dStr = curr.toISOString().substring(0, 10);
            const [y, m, d] = dStr.split('-');
            labels.push(`${d}/${m}`);

            const valReal = histMap.get(dStr);
            histValues.push(valReal !== undefined ? valReal : null);
            pastPredValues.push(dStr < todayStr ? (predMap.get(dStr) || null) : null);
            futurePredValues.push(dStr >= todayStr ? (predMap.get(dStr) || null) : null);

            curr.setDate(curr.getDate() + 1);
        }
        const lastRealIdx = histValues.findLastIndex(v => v !== null);
        if (lastRealIdx !== -1) {
            const anchorValue = histValues[lastRealIdx];
            futurePredValues[lastRealIdx] = anchorValue;
        }
    }

    return {
      labels,
      datasets: [
        {
          label: 'Vendas Reais',
          data: histValues,
          borderColor: brand.color === 'blue' ? '#2563eb' : brand.color === 'orange' ? '#ea580c' : '#16a34a',
          backgroundColor: brand.color === 'blue' ? 'rgba(37, 99, 235, 0.5)' : 'rgba(22, 163, 74, 0.5)',
          tension: 0.3, spanGaps: true, order: 1, pointRadius: 3
        },
        {
          label: 'IA (Passado)',
          data: pastPredValues,
          borderColor: '#9333ea', backgroundColor: 'rgba(147, 51, 234, 0.2)',
          borderDash: [5, 5], tension: 0.3, spanGaps: true, order: 2, pointRadius: 0
        },
        {
          label: 'Previsão Futura',
          data: futurePredValues,
          borderColor: '#9ca3af', backgroundColor: 'rgba(156, 163, 175, 0.5)',
          borderDash: [5, 5], tension: 0.3, spanGaps: true, order: 3, pointRadius: 3
        }
      ]
    }
  }
  
  const theme = { bg: 'bg-green-100', text: 'text-green-600' }

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <div className="mb-8 flex justify-between items-center">
        <div className="flex items-center gap-3">
            <div className={`p-2 rounded-lg ${theme.bg}`}>{brand.icon}</div>
            <div>
                <h1 className="text-3xl font-bold text-gray-800">{brand.name} 🚀</h1>
                <p className="text-gray-500">Painel de Inteligência • {brand.name === 'AgroPredict' ? 'Revenda' : 'Varejo'}</p>
            </div>
        </div>
        <div className="flex items-center gap-4">
            <div className="hidden md:flex items-center gap-3 bg-white px-4 py-2 rounded-full shadow-sm border border-gray-100">
                <div className="bg-gray-100 p-2 rounded-full">
                    <User size={18} className="text-gray-600" />
                </div>
                <div className="flex flex-col">
                    <span className="text-xs text-gray-400 font-bold uppercase">Logado como</span>
                    <span className="text-sm font-semibold text-gray-700">{userEmail}</span>
                </div>
            </div>
            <button onClick={handleLogout} className="flex items-center gap-2 bg-white text-red-500 border border-red-100 px-4 py-2 rounded-full shadow-sm hover:bg-red-50 transition font-medium">
                <LogOut size={18} /> <span className="hidden sm:inline">Sair</span>
            </button>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100">
          <div className="flex items-center gap-4">
            <div className={`p-3 rounded-lg ${brand.color === 'blue' ? 'bg-indigo-100 text-indigo-600' : 'bg-blue-100 text-blue-600'}`}><Activity size={24} /></div>
            <div><p className="text-sm text-gray-500">Vendas Hoje</p><h3 className="text-2xl font-bold text-gray-800">R$ 1.250</h3></div>
          </div>
        </div>
        <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100">
          <div className="flex items-center gap-4">
            <div className={`p-3 rounded-lg ${theme.bg} ${theme.text}`}><TrendingUp size={24} /></div>
            <div><p className="text-sm text-gray-500">Previsão Futura</p><h3 className={`text-2xl font-bold ${theme.text}`}>{loading ? '...' : `${predictionTotal.toFixed(0)} un.`}</h3></div>
          </div>
        </div>
        <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100">
          <div className="flex items-center gap-4">
            <div className="p-3 bg-yellow-100 rounded-lg text-yellow-600"><AlertTriangle size={24} /></div>
            <div><p className="text-sm text-gray-500">Atenção</p><h3 className={`text-2xl font-bold ${alerts.length > 0 ? 'text-yellow-600' : 'text-gray-600'}`}>{loading ? '...' : `${alerts.length}`}</h3></div>
          </div>
        </div>
        <div className={`bg-white p-6 rounded-xl shadow-sm border transition-colors duration-500 ${currentTemp && (currentTemp < 2 || currentTemp > 8) ? 'border-red-300 bg-red-50' : 'border-gray-100'}`}>
          <div className="flex items-center gap-4">
            <div className={`p-3 rounded-lg ${currentTemp && (currentTemp < 2 || currentTemp > 8) ? 'bg-red-200 text-red-700 animate-pulse' : 'bg-cyan-100 text-cyan-600'}`}><Thermometer size={24} /></div>
            <div><p className="text-sm text-gray-500">Ambiente</p><h3 className={`text-2xl font-bold ${currentTemp && (currentTemp < 2 || currentTemp > 8) ? 'text-red-700' : 'text-gray-800'}`}>{currentTemp ? `${currentTemp}°C` : '--'}</h3></div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100 lg:col-span-1 h-fit">
            <h2 className="text-xl font-bold mb-4 flex items-center gap-2 text-gray-600">
                🤖 Sugestões IA <span className="text-xs bg-purple-100 text-purple-700 px-2 py-1 rounded-full">Beta</span>
            </h2>
            <div className="space-y-4">
                {alerts.length === 0 && !loading && (
                    <div className="text-center py-8 text-gray-400 bg-gray-50 rounded-lg border border-dashed border-gray-200"><CheckCircle className="mx-auto mb-2 opacity-50" /><p className="text-sm">Tudo certo por aqui.</p></div>
                )}
                {alerts.map((alert) => {
                    let badgeColor = "bg-yellow-50 text-yellow-700 border-yellow-100";
                    let badgeText = "Estoque Parado";
                    let borderColor = "#eab308";
                    let icon = <AlertTriangle size={14} />;
                    let detailInfo = null;
                    let diffDays = 0;

                    if (alert.products?.last_restock_date) {
                        const entryDate = new Date(alert.products.last_restock_date);
                        const diffTime = Math.abs(new Date().getTime() - entryDate.getTime());
                        diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24)); 
                    }

                    if (alert.alert_type === 'expiration') {
                        badgeColor = "bg-red-50 text-red-700 border-red-100";
                        badgeText = "Vencimento Próximo";
                        borderColor = "#ef4444";
                        icon = <Calendar size={14} />;
                        detailInfo = (<div className="flex items-center gap-1 mt-1 text-xs text-red-600 font-medium bg-red-50 p-1.5 rounded w-fit"><Calendar size={12} /> Vence em: 25/02/2026</div>);
                    } else if (alert.alert_type === 'restock') {
                        badgeColor = "bg-orange-50 text-orange-700 border-orange-100";
                        badgeText = "Risco de Ruptura";
                        borderColor = "#f97316";
                        icon = <TrendingUp size={14} className="rotate-180" />;
                        detailInfo = (<div className="flex items-center gap-1 mt-1 text-xs text-orange-600 font-medium bg-orange-50 p-1.5 rounded w-fit"><AlertTriangle size={12} /> Estoque Crítico</div>);
                    } else if (alert.alert_type === 'smart_pricing') {
                        badgeColor = "bg-purple-50 text-purple-700 border-purple-100";
                        badgeText = "✨ Oportunidade IA";
                        borderColor = "#8b5cf6";
                        icon = <TrendingUp size={14} />;
                        detailInfo = (<div className="flex items-center gap-1 mt-1 text-xs text-gray-500 font-medium bg-gray-50 p-1.5 rounded w-fit"><Clock size={12} /> Parado há: {diffDays} dias</div>);
                    }
                    
                    const isExpanded = expandedAlert === alert.id;
                    return (
                        <div key={alert.id} className="border border-l-4 p-4 rounded-lg bg-white shadow-sm hover:shadow-md transition-all cursor-pointer" style={{ borderLeftColor: borderColor, borderColor: '#f3f4f6' }} onClick={() => setExpandedAlert(isExpanded ? null : alert.id)}>
                            <div className="flex justify-between items-start mb-2">
                                <span className={`text-[10px] font-bold px-2 py-1 rounded border uppercase flex items-center gap-1 ${badgeColor}`}>{icon} {badgeText}</span>
                                <span className="text-xs text-gray-400">Há 2h</span>
                            </div>
                            <h3 className="font-bold text-gray-800 text-sm mb-1">{alert.products?.name || 'Produto Desconhecido'}</h3>
                            {detailInfo}
                            <div className="flex justify-between items-end mt-3">
                                <div>
                                    <p className="text-xs text-gray-400 line-through">De: R$ {alert.products?.current_price?.toFixed(2)}</p>
                                    <p className="text-lg font-bold text-gray-800">Por: <span className="text-green-600">R$ {alert.suggested_price}</span></p>
                                </div>
                                {isExpanded ? <ChevronUp size={18} className="text-gray-400"/> : <ChevronDown size={18} className="text-gray-400"/>}
                            </div>
                            {isExpanded && (
                                <div className="mt-3 pt-3 border-t border-gray-100 animate-in fade-in slide-in-from-top-2 duration-200">
                                    <div className="grid grid-cols-2 gap-2 text-xs text-gray-500 mb-3">
                                        <div className="bg-gray-50 p-2 rounded">
                                            <span className="block font-semibold text-gray-700">Estoque Atual</span>
                                            <span className="text-lg font-bold text-gray-800">{alert.products?.current_stock ?? alert.current_stock ?? 0} <span className="text-xs font-normal text-gray-500">un.</span></span>
                                        </div>
                                        <div className="bg-gray-50 p-2 rounded">
                                            <span className="block font-semibold text-gray-700">{alert.alert_type === 'smart_pricing' ? 'Potencial' : alert.alert_type === 'restock' ? 'Em Risco' : 'Recupera'}</span>
                                            <span className={alert.alert_type === 'restock' ? "text-orange-600 font-bold" : "text-green-600 font-bold"}>R$ {alert.projected_revenue}</span>
                                        </div>
                                    </div>
                                    <div className="flex gap-2">
                                        <button className="flex-1 bg-gray-900 text-white py-2 rounded-md text-xs font-medium hover:bg-gray-800 transition shadow-sm flex justify-center items-center gap-1"><CheckCircle size={14}/> Aprovar</button>
                                        <button className="px-3 border border-gray-200 rounded-md hover:bg-red-50 text-gray-400 hover:text-red-500 transition"><XCircle size={16} /></button>
                                    </div>
                                </div>
                            )}
                        </div>
                    );
                })}
            </div>
        </div>

        <div className="lg:col-span-2 space-y-8">
            <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100">
                <div className="flex justify-between items-center mb-6">
                    <div className="flex items-center gap-4">
                        <h2 className="text-xl font-semibold text-gray-600">Análise:</h2>
                        <select className="p-2 border rounded bg-gray-50 text-gray-500 font-bold" value={selectedProductId} onChange={e => setSelectedProductId(e.target.value)}>
                            {products.map(p => <option className='text-gray-600 font-bold' key={p.id} value={p.id}>{p.name}</option>)}
                        </select>
                    </div>
                    <div className="flex bg-gray-100 p-1 rounded-lg">
                        <button onClick={() => setViewMode('daily')} className={`px-3 py-1 text-xs text-gray-600 font-bold rounded ${viewMode==='daily'?'bg-white shadow':''}`}>Diário</button>
                        <button onClick={() => setViewMode('monthly')} className={`px-3 py-1 text-xs text-gray-600 font-bold rounded ${viewMode==='monthly'?'bg-white shadow':''}`}>Mensal</button>
                    </div>
                </div>
                <div className="h-[300px]">
                    {loading ? '...' : <Line options={{ maintainAspectRatio: false }} data={generateChartData()} />}
                </div>
            </div>
            
            <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100">
                <div className="flex justify-between items-center mb-4">
                    <h2 className="text-xl font-semibold flex items-center gap-2 text-gray-600"><Smartphone className="text-blue-500" /> Digitalizações Recentes</h2>
                </div>
                 <div className="overflow-hidden">
                    <table className="w-full text-left">
                        <thead className="bg-gray-50 text-gray-500 text-xs uppercase">
                            <tr>
                                <th className="px-4 py-3">Produto</th>
                                <th className="px-4 py-3">Qtd</th>
                                <th className="px-4 py-3">Total</th>
                                <th className="px-4 py-3">Status</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-gray-100">
                            {recentScans.length === 0 ? (
                                <tr><td colSpan={4} className="px-4 py-8 text-center text-gray-400 text-sm">Nenhuma nota digitalizada recentemente.</td></tr>
                            ) : recentScans.map((scan) => (
                                <tr key={scan.id}>
                                    <td className="px-4 py-3 font-medium text-gray-800">{scan.produto}</td>
                                    <td className="px-4 py-3 text-gray-600">{scan.quantidade}</td>
                                    <td className="px-4 py-3 font-bold text-gray-800">R$ {scan.total?.toFixed(2)}</td>
                                    <td className="px-4 py-3"><span className={`px-2 py-1 rounded text-xs font-medium ${scan.status === 'processado' ? 'bg-green-100 text-green-700' : 'bg-yellow-100 text-yellow-700'}`}>{scan.status}</span></td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
      </div>
    </div>
  )
}