import 'react-native-url-polyfill/auto';
import React, { useState, useEffect } from 'react';
import { 
  StyleSheet, Text, View, TextInput, TouchableOpacity, Image, ScrollView, 
  Alert, ActivityIndicator, Modal, FlatList, KeyboardAvoidingView, Platform 
} from 'react-native';
import * as ImagePicker from 'expo-image-picker';
import axios from 'axios';
import { Ionicons } from '@expo/vector-icons';
import { createClient, Session } from '@supabase/supabase-js';

// --- CONFIGURAÇÃO ---
const API_URL = process.env.EXPO_PUBLIC_API_URL;
const SUPABASE_URL = process.env.EXPO_PUBLIC_SUPABASE_URL;
const SUPABASE_KEY = process.env.EXPO_PUBLIC_SUPABASE_KEY;

const supabase = createClient(SUPABASE_URL!, SUPABASE_KEY!);

// --- TIPAGENS ---
interface Product { id: string; name: string; }
interface SaleForm { 
    product: string; 
    quantity: string; 
    unit_price: string; 
    total: string; 
    raw_text: string;
    sale_date?: string; // <--- NOVO CAMPO DATA
}
interface IAResponse { success: boolean; data: { items: any[]; raw_text: string; sale_date?: string }; }

export default function App() {
  const [session, setSession] = useState<Session | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    supabase.auth.getSession().then(({ data: { session } }) => {
      setSession(session);
      setLoading(false);
    });
    supabase.auth.onAuthStateChange((_event, session) => setSession(session));
  }, []);

  if (loading) return <View style={styles.centerContainer}><ActivityIndicator size="large" color="#16a34a" /></View>;

  return session && session.user ? <ScannerScreen session={session} /> : <LoginScreen />;
}

function LoginScreen() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);

  async function handleLogin() {
    setLoading(true);
    const { error } = await supabase.auth.signInWithPassword({ email, password });
    if (error) Alert.alert('Erro', error.message);
    setLoading(false);
  }

  return (
    <View style={styles.loginContainer}>
        <View style={styles.loginHeader}>
            <View style={styles.logoCircle}><Ionicons name="leaf" size={50} color="#16a34a" /></View>
            <Text style={styles.loginTitle}>AgroPredict</Text>
        </View>
        <View style={styles.loginCard}>
            <TextInput style={styles.input} placeholder="Email" value={email} onChangeText={setEmail} autoCapitalize="none"/>
            <TextInput style={styles.input} placeholder="Senha" value={password} onChangeText={setPassword} secureTextEntry/>
            <TouchableOpacity style={styles.buttonSuccess} onPress={handleLogin} disabled={loading}>
                {loading ? <ActivityIndicator color="#FFF" /> : <Text style={styles.buttonText}>Entrar</Text>}
            </TouchableOpacity>
        </View>
    </View>
  );
}

function ScannerScreen({ session }: { session: Session }) {
  const [image, setImage] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<SaleForm | null>(null);
  const [productsList, setProductsList] = useState<Product[]>([]); 
  const [filteredProducts, setFilteredProducts] = useState<Product[]>([]);
  const [searchModalVisible, setSearchModalVisible] = useState(false);
  const [profileModalVisible, setProfileModalVisible] = useState(false);
  const [searchText, setSearchText] = useState('');

  useEffect(() => { fetchProducts(); }, []);

  const fetchProducts = async () => {
    try {
      const response = await axios.get<Product[]>(`${API_URL}/products`);
      setProductsList(response.data);
      setFilteredProducts(response.data); 
    } catch (error) { console.log("Erro produtos", error); }
  };

  const pickImage = async () => {
    const { status } = await ImagePicker.requestCameraPermissionsAsync();
    if (status !== 'granted') return Alert.alert('Ops', 'Precisamos da câmera!');
    let result = await ImagePicker.launchCameraAsync({ mediaTypes: ImagePicker.MediaTypeOptions.Images, allowsEditing: true, quality: 0.8 });
    if (!result.canceled && result.assets) { setImage(result.assets[0].uri); setResult(null); }
  };

  const handleAnalyze = async () => {
    if (!image) return;
    setLoading(true);
    const formData = new FormData();
    formData.append('file', { uri: image, name: 'photo.jpg', type: 'image/jpeg' } as any); 

    try {
      const response = await axios.post<IAResponse>(`${API_URL}/analyze-receipt`, formData, { headers: { 'Content-Type': 'multipart/form-data' } });
      if (response.data.success) {
        const item = response.data.data.items[0]; 
        if (item) {
          const foundProduct = productsList.find(p => p.name.toLowerCase().includes(item.product.toLowerCase()) || item.product.toLowerCase().includes(p.name.toLowerCase()));
          
          setResult({
            product: foundProduct ? foundProduct.name : item.product, 
            quantity: item.quantity.toString(),
            unit_price: item.unit_price.toString(),
            total: item.total.toString(),
            raw_text: response.data.data.raw_text,
            sale_date: response.data.data.sale_date // <--- GUARDA A DATA AQUI
          });
        } else {
          Alert.alert("IA", "Não identifiquei itens claros.");
          setResult({ product: '', quantity: '1', unit_price: '0', total: '0', raw_text: '' });
        }
      }
    } catch (error) { Alert.alert('Erro', 'Falha na IA.'); } finally { setLoading(false); }
  };

  const handleSave = async () => {
    if (!result) return;
    setLoading(true);
    try {
      const payload = {
        product: result.product,
        quantity: parseInt(result.quantity) || 0,
        unit_price: parseFloat(result.unit_price.replace(',', '.')) || 0,
        total: parseFloat(result.total.replace(',', '.')) || 0,
        raw_text: result.raw_text || 'Inserção manual',
        sale_date: result.sale_date // <--- ENVIA A DATA AQUI
      };
      const response = await axios.post<{success: boolean}>(`${API_URL}/save-sale`, payload);
      if (response.data.success) {
        Alert.alert("Sucesso! 🚀", `Venda salva em: ${result.sale_date || 'Hoje'}`);
        setImage(null);
        setResult(null);
      }
    } catch (error) { Alert.alert("Erro", "Falha ao salvar."); } finally { setLoading(false); }
  };

  // ... (Funções handleSearch e handleLogout permanecem iguais, omiti para poupar espaço mas mantenha as suas) ...
  const handleSearch = (text: string) => { setSearchText(text); if (text) { const newData = productsList.filter(item => item.name.toUpperCase().includes(text.toUpperCase())); setFilteredProducts(newData); } else { setFilteredProducts(productsList); } };
  const handleLogout = async () => { await supabase.auth.signOut(); };

  return (
    <ScrollView contentContainerStyle={styles.container}>
      <View style={styles.headerRow}>
          <View><Text style={styles.title}>AgroPredict 📱</Text><Text style={styles.subtitle}>Scanner de Notas</Text></View>
          <TouchableOpacity onPress={() => setProfileModalVisible(true)}><Ionicons name="person-circle" size={40} color="#16a34a" /></TouchableOpacity>
      </View>

      <TouchableOpacity style={styles.imageBox} onPress={pickImage}>
        {image ? <Image source={{ uri: image }} style={styles.image} /> : <View style={{alignItems: 'center'}}><Ionicons name="camera-outline" size={50} color="#7f8c8d" /><Text style={styles.imageText}>Tocar para fotografar</Text></View>}
      </TouchableOpacity>

      {image && !result && (
        <TouchableOpacity style={styles.buttonPrimary} onPress={handleAnalyze} disabled={loading}>
          {loading ? <ActivityIndicator color="#FFF" /> : <Text style={styles.buttonText}>⚡ Ler Nota Fiscal</Text>}
        </TouchableOpacity>
      )}

      {result && (
        <View style={styles.card}>
            {/* 🟢 MOSTRAR A DATA IDENTIFICADA PARA O USUÁRIO */}
            {result.sale_date && (
                <View style={{backgroundColor: '#dcfce7', padding: 8, borderRadius: 5, marginBottom: 10, flexDirection: 'row', alignItems: 'center'}}>
                    <Ionicons name="calendar" size={16} color="#16a34a" style={{marginRight: 5}}/>
                    <Text style={{color: '#166534', fontWeight: 'bold'}}>Data da Nota: {result.sale_date}</Text>
                </View>
            )}

          <Text style={styles.label}>Produto:</Text>
          <TouchableOpacity style={[styles.selector, !productsList.some(p => p.name === result.product) && styles.selectorWarning]} onPress={() => { setSearchText(''); setFilteredProducts(productsList); setSearchModalVisible(true); }}>
            <Text style={{fontSize: 16, color: result.product ? '#000' : '#aaa', flex: 1}}>{result.product || "Selecione..."}</Text>
            <Ionicons name="search" size={20} color="#666" />
          </TouchableOpacity>

          <View style={styles.row}>
            <View style={{flex: 1, marginRight: 5}}><Text style={styles.label}>Qtd:</Text><TextInput style={styles.input} keyboardType="numeric" value={result.quantity} onChangeText={(t) => { const totalVal = (parseFloat(t || '0') * parseFloat(result.unit_price || '0')).toFixed(2); setResult({...result, quantity: t, total: totalVal}); }}/></View>
            <View style={{flex: 1, marginLeft: 5}}><Text style={styles.label}>Preço Un:</Text><TextInput style={styles.input} keyboardType="numeric" value={result.unit_price} onChangeText={(t) => { const totalVal = (parseFloat(result.quantity || '0') * parseFloat(t || '0')).toFixed(2); setResult({...result, unit_price: t, total: totalVal}); }}/></View>
          </View>
          <Text style={styles.totalText}>Total: R$ {result.total}</Text>
          <TouchableOpacity style={styles.buttonSuccess} onPress={handleSave} disabled={loading}>{loading ? <ActivityIndicator color="#FFF" /> : <Text style={styles.buttonText}>✅ Confirmar Venda</Text>}</TouchableOpacity>
        </View>
      )}

      {/* ... MODAIS DE BUSCA E PERFIL (Mantenha o código dos modais que você já tem no final do arquivo) ... */}
      <Modal visible={searchModalVisible} animationType="slide" onRequestClose={() => setSearchModalVisible(false)}>
        <KeyboardAvoidingView behavior={Platform.OS === "ios" ? "padding" : "height"} style={styles.modalContainer}>
            <View style={styles.modalHeader}>
                <Text style={styles.modalTitle}>Buscar Produto</Text>
                <TouchableOpacity onPress={() => setSearchModalVisible(false)}><Ionicons name="close" size={28} color="#333" /></TouchableOpacity>
            </View>
            <View style={styles.searchContainer}>
                <Ionicons name="search" size={20} color="#999" style={{marginRight: 10}} />
                <TextInput style={styles.searchInput} placeholder="Busque ou cadastre..." value={searchText} onChangeText={handleSearch} autoFocus={true} />
            </View>
            <FlatList data={filteredProducts} keyExtractor={(item) => item.id} keyboardShouldPersistTaps="handled" renderItem={({item}) => (<TouchableOpacity style={styles.modalItem} onPress={() => { if (result) setResult({...result, product: item.name}); setSearchModalVisible(false); }}><Text style={styles.modalItemText}>{item.name}</Text><Ionicons name="chevron-forward" size={18} color="#ddd" /></TouchableOpacity>)} ListEmptyComponent={() => (<View style={{padding: 20, alignItems: 'center'}}><Text style={{color: '#999'}}>Nada encontrado.</Text></View>)}/>
        </KeyboardAvoidingView>
      </Modal>

      <Modal visible={profileModalVisible} transparent={true} animationType="fade" onRequestClose={() => setProfileModalVisible(false)}>
        <View style={styles.modalOverlay}>
            <View style={styles.profileCard}>
                <Ionicons name="person-circle" size={80} color="#cbd5e1" />
                <Text style={styles.profileTitle}>Perfil</Text>
                <Text style={styles.profileEmail}>{session?.user?.email}</Text>
                <TouchableOpacity style={styles.logoutButton} onPress={handleLogout}><Ionicons name="log-out-outline" size={20} color="#fff" style={{marginRight: 8}} /><Text style={styles.buttonText}>Sair</Text></TouchableOpacity>
                <TouchableOpacity style={{marginTop: 15}} onPress={() => setProfileModalVisible(false)}><Text style={{color: '#999'}}>Fechar</Text></TouchableOpacity>
            </View>
        </View>
      </Modal>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  centerContainer: { flex: 1, justifyContent: 'center', alignItems: 'center', backgroundColor: '#f0f2f5' },
  container: { flexGrow: 1, padding: 20, paddingTop: 60, backgroundColor: '#f0f2f5', alignItems: 'center' },
  headerRow: { width: '100%', flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 },
  title: { fontSize: 28, fontWeight: 'bold', color: '#16a34a' },
  subtitle: { fontSize: 16, color: '#7f8c8d' },
  loginContainer: { flex: 1, justifyContent: 'center', padding: 20, backgroundColor: '#f0f2f5' },
  loginHeader: { alignItems: 'center', marginBottom: 40 },
  logoCircle: { backgroundColor: '#dcfce7', padding: 20, borderRadius: 50, marginBottom: 15 },
  loginTitle: { fontSize: 32, fontWeight: 'bold', color: '#1f2937' },
  loginCard: { backgroundColor: '#FFF', padding: 25, borderRadius: 20, shadowColor: '#000', shadowOpacity: 0.1, elevation: 5 },
  imageBox: { width: '100%', height: 200, backgroundColor: '#e2e8f0', borderRadius: 15, justifyContent: 'center', alignItems: 'center', marginBottom: 20, borderStyle: 'dashed', borderWidth: 2, borderColor: '#cbd5e1' },
  image: { width: '100%', height: '100%', borderRadius: 13 },
  imageText: { color: '#7f8c8d', fontSize: 14, marginTop: 10 },
  buttonPrimary: { backgroundColor: '#2563eb', padding: 15, borderRadius: 12, width: '100%', alignItems: 'center', shadowColor: '#2563eb', elevation: 5 },
  buttonSuccess: { backgroundColor: '#16a34a', padding: 15, borderRadius: 12, width: '100%', alignItems: 'center', marginTop: 10 },
  buttonText: { color: '#FFF', fontSize: 16, fontWeight: 'bold' },
  card: { backgroundColor: '#FFF', padding: 20, borderRadius: 16, width: '100%', elevation: 3 },
  label: { fontSize: 14, color: '#64748b', marginBottom: 5, fontWeight: '600' },
  input: { backgroundColor: '#f8fafc', borderWidth: 1, borderColor: '#e2e8f0', padding: 12, borderRadius: 8, marginBottom: 15, fontSize: 16, color: '#334155' },
  selector: { backgroundColor: '#f8fafc', borderWidth: 1, borderColor: '#2563eb', padding: 12, borderRadius: 8, marginBottom: 15, flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  selectorWarning: { borderColor: '#eab308', backgroundColor: '#fefce8' }, 
  row: { flexDirection: 'row', justifyContent: 'space-between' },
  totalText: { fontSize: 18, fontWeight: 'bold', color: '#16a34a', textAlign: 'right', marginBottom: 15 },
  modalContainer: { flex: 1, backgroundColor: '#fff', paddingTop: 40 },
  modalHeader: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', padding: 20, borderBottomWidth: 1, borderBottomColor: '#eee' },
  modalTitle: { fontSize: 22, fontWeight: 'bold', color: '#333' },
  searchContainer: { flexDirection: 'row', alignItems: 'center', backgroundColor: '#f1f1f1', margin: 15, paddingHorizontal: 15, borderRadius: 10, height: 50 },
  searchInput: { flex: 1, fontSize: 16, height: '100%' },
  modalItem: { padding: 15, borderBottomWidth: 1, borderBottomColor: '#f5f5f5', flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  modalItemText: { fontSize: 16, color: '#333' },
  modalOverlay: { flex: 1, backgroundColor: 'rgba(0,0,0,0.5)', justifyContent: 'center', alignItems: 'center', padding: 20 },
  profileCard: { backgroundColor: '#fff', width: '100%', padding: 25, borderRadius: 20, alignItems: 'center', elevation: 5 },
  profileTitle: { fontSize: 18, fontWeight: 'bold', color: '#333', marginTop: 10 },
  profileEmail: { fontSize: 16, color: '#666', marginBottom: 30 },
  logoutButton: { backgroundColor: '#ef4444', flexDirection: 'row', alignItems: 'center', paddingVertical: 12, paddingHorizontal: 30, borderRadius: 10, width: '100%', justifyContent: 'center' }
});