import React, { useState, useEffect, createContext, useContext } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import axios from 'axios';
import './App.css';

// Context for user authentication
const AuthContext = createContext();

// API configuration
const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Set up axios defaults
axios.defaults.headers.common['Content-Type'] = 'application/json';

// Auth provider component
function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem('token');
    if (token) {
      axios.defaults.headers.common['Authorization'] = `Bearer ${token}`;
      // Verify token validity
      axios.get(`${API}/auth/me`)
        .then(response => {
          setUser(response.data);
        })
        .catch(() => {
          localStorage.removeItem('token');
          delete axios.defaults.headers.common['Authorization'];
        })
        .finally(() => setLoading(false));
    } else {
      setLoading(false);
    }
  }, []);

  const login = async (username, password) => {
    try {
      console.log('Attempting login with:', { username });
      const response = await axios.post(`${API}/auth/login`, { username, password });
      console.log('Login response:', response.data);
      
      const { access_token, user: userData } = response.data;
      
      localStorage.setItem('token', access_token);
      axios.defaults.headers.common['Authorization'] = `Bearer ${access_token}`;
      setUser(userData);
      
      return { success: true };
    } catch (error) {
      console.error('Login error:', error.response?.data || error.message);
      return { success: false, error: error.response?.data?.detail || 'Erreur de connexion' };
    }
  };

  const logout = () => {
    localStorage.removeItem('token');
    delete axios.defaults.headers.common['Authorization'];
    setUser(null);
  };

  const register = async (userData) => {
    try {
      await axios.post(`${API}/auth/register`, userData);
      return { success: true };
    } catch (error) {
      return { success: false, error: error.response?.data?.detail || 'Erreur d\'inscription' };
    }
  };

  return (
    <AuthContext.Provider value={{ user, login, logout, register, loading }}>
      {children}
    </AuthContext.Provider>
  );
}

function useAuth() {
  return useContext(AuthContext);
}

// Login component
function Login() {
  const [credentials, setCredentials] = useState({ username: '', password: '' });
  const [error, setError] = useState('');
  const [isRegistering, setIsRegistering] = useState(false);
  const [registerData, setRegisterData] = useState({
    username: '', email: '', full_name: '', password: '', role: 'student'
  });
  
  const { login, register } = useAuth();

  const handleLogin = async (e) => {
    e.preventDefault();
    setError('');
    
    const result = await login(credentials.username, credentials.password);
    if (!result.success) {
      setError(result.error);
    }
  };

  const handleRegister = async (e) => {
    e.preventDefault();
    setError('');
    
    const result = await register(registerData);
    if (result.success) {
      setIsRegistering(false);
      setError('Compte créé avec succès! Vous pouvez maintenant vous connecter.');
    } else {
      setError(result.error);
    }
  };

  if (isRegistering) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-900 to-indigo-900 flex items-center justify-center p-4">
        <div className="bg-white rounded-lg shadow-xl p-8 w-full max-w-md">
          <h2 className="text-2xl font-bold text-center mb-6 text-gray-800">
            Créer un compte
          </h2>
          
          {error && (
            <div className="mb-4 p-3 bg-red-100 border border-red-400 text-red-700 rounded">
              {error}
            </div>
          )}
          
          <form onSubmit={handleRegister} className="space-y-4">
            <input
              type="text"
              placeholder="Nom d'utilisateur"
              className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              value={registerData.username}
              onChange={(e) => setRegisterData({...registerData, username: e.target.value})}
              required
            />
            <input
              type="email"
              placeholder="Email"
              className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              value={registerData.email}
              onChange={(e) => setRegisterData({...registerData, email: e.target.value})}
              required
            />
            <input
              type="text"
              placeholder="Nom complet"
              className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              value={registerData.full_name}
              onChange={(e) => setRegisterData({...registerData, full_name: e.target.value})}
              required
            />
            <select
              className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              value={registerData.role}
              onChange={(e) => setRegisterData({...registerData, role: e.target.value})}
            >
              <option value="student">Étudiant</option>
              <option value="teacher">Enseignant</option>
              <option value="admin">Administrateur</option>
            </select>
            <input
              type="password"
              placeholder="Mot de passe"
              className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              value={registerData.password}
              onChange={(e) => setRegisterData({...registerData, password: e.target.value})}
              required
            />
            <button
              type="submit"
              className="w-full bg-blue-600 text-white p-3 rounded-lg hover:bg-blue-700 transition duration-200"
            >
              Créer le compte
            </button>
          </form>
          
          <button
            onClick={() => setIsRegistering(false)}
            className="w-full mt-4 text-blue-600 hover:text-blue-800 transition duration-200"
          >
            Retour à la connexion
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-900 to-indigo-900 flex items-center justify-center p-4">
      <div className="bg-white rounded-lg shadow-xl p-8 w-full max-w-md">
        <h1 className="text-3xl font-bold text-center mb-2 text-gray-800">ICD201</h1>
        <p className="text-center text-gray-600 mb-6">Technologies numériques et innovations</p>
        
        {error && (
          <div className="mb-4 p-3 bg-red-100 border border-red-400 text-red-700 rounded">
            {error}
          </div>
        )}
        
        <form onSubmit={handleLogin} className="space-y-4">
          <input
            type="text"
            placeholder="Nom d'utilisateur"
            className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            value={credentials.username}
            onChange={(e) => setCredentials({...credentials, username: e.target.value})}
            required
          />
          <input
            type="password"
            placeholder="Mot de passe"
            className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            value={credentials.password}
            onChange={(e) => setCredentials({...credentials, password: e.target.value})}
            required
          />
          <button
            type="submit"
            className="w-full bg-blue-600 text-white p-3 rounded-lg hover:bg-blue-700 transition duration-200"
          >
            Se connecter
          </button>
        </form>
        
        <button
          onClick={() => setIsRegistering(true)}
          className="w-full mt-4 text-blue-600 hover:text-blue-800 transition duration-200"
        >
          Créer un nouveau compte
        </button>
      </div>
    </div>
  );
}

// Dashboard component
function Dashboard() {
  const { user, logout } = useAuth();
  const [courses, setCourses] = useState([]);
  const [course, setCourse] = useState(null);
  const [resources, setResources] = useState([]);
  const [progress, setProgress] = useState([]);
  const [activeTab, setActiveTab] = useState('overview');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const [coursesRes, resourcesRes] = await Promise.all([
        axios.get(`${API}/courses`),
        axios.get(`${API}/resources`)
      ]);
      
      setCourses(coursesRes.data);
      setResources(resourcesRes.data);
      
      // Load ICD201 course if exists
      const icd201 = coursesRes.data.find(c => c.code === 'ICD201');
      if (icd201) {
        setCourse(icd201);
      }
      
      // Load student progress if student
      if (user.role === 'student') {
        const progressRes = await axios.get(`${API}/progress/student/${user.id}`);
        setProgress(progressRes.data);
      }
    } catch (error) {
      console.error('Error loading data:', error);
    } finally {
      setLoading(false);
    }
  };

  const initializeCurriculum = async () => {
    try {
      await axios.post(`${API}/initialize-icd201`);
      await loadData();
      alert('Curriculum ICD201 initialisé avec succès!');
    } catch (error) {
      alert('Erreur lors de l\'initialisation: ' + (error.response?.data?.detail || error.message));
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-100 flex items-center justify-center">
        <div className="text-xl">Chargement...</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-100">
      {/* Header */}
      <header className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-4">
            <div>
              <h1 className="text-2xl font-bold text-gray-900">ICD201 - Système de Gestion</h1>
              <p className="text-sm text-gray-600">Technologies numériques et innovations</p>
            </div>
            <div className="flex items-center space-x-4">
              <span className="text-sm text-gray-700">
                {user.full_name} ({user.role})
              </span>
              <button
                onClick={logout}
                className="bg-red-600 text-white px-4 py-2 rounded-lg hover:bg-red-700 transition duration-200"
              >
                Déconnexion
              </button>
            </div>
          </div>
        </div>
      </header>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Navigation Tabs */}
        <div className="border-b border-gray-200 mb-8">
          <nav className="-mb-px flex space-x-8">
            {['overview', 'curriculum', 'resources', 'progress'].map((tab) => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                className={`py-2 px-1 border-b-2 font-medium text-sm ${
                  activeTab === tab
                    ? 'border-blue-500 text-blue-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                }`}
              >
                {tab === 'overview' && 'Vue d\'ensemble'}
                {tab === 'curriculum' && 'Curriculum'}
                {tab === 'resources' && 'Ressources'}
                {tab === 'progress' && 'Progrès'}
              </button>
            ))}
          </nav>
        </div>

        {/* Content */}
        {activeTab === 'overview' && (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            <div className="bg-white p-6 rounded-lg shadow">
              <h3 className="text-lg font-semibold mb-2">Cours Disponibles</h3>
              <p className="text-3xl font-bold text-blue-600">{courses.length}</p>
            </div>
            <div className="bg-white p-6 rounded-lg shadow">
              <h3 className="text-lg font-semibold mb-2">Ressources</h3>
              <p className="text-3xl font-bold text-green-600">{resources.length}</p>
            </div>
            <div className="bg-white p-6 rounded-lg shadow">
              <h3 className="text-lg font-semibelt mb-2">Mon Rôle</h3>
              <p className="text-xl font-semibold text-purple-600 capitalize">{user.role}</p>
            </div>
            
            {(user.role === 'admin' || user.role === 'teacher') && !course && (
              <div className="col-span-full">
                <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
                  <h3 className="text-lg font-semibold text-yellow-800 mb-2">
                    Initialiser le Curriculum ICD201
                  </h3>
                  <p className="text-yellow-700 mb-4">
                    Le curriculum ICD201 conforme aux standards de l'Ontario n'est pas encore initialisé.
                  </p>
                  <button
                    onClick={initializeCurriculum}
                    className="bg-yellow-600 text-white px-4 py-2 rounded-lg hover:bg-yellow-700"
                  >
                    Initialiser le Curriculum
                  </button>
                </div>
              </div>
            )}
          </div>
        )}

        {activeTab === 'curriculum' && (
          <div>
            {course ? (
              <div className="space-y-6">
                <div className="bg-white p-6 rounded-lg shadow">
                  <h2 className="text-2xl font-bold mb-2">{course.title}</h2>
                  <p className="text-gray-600 mb-4">{course.description}</p>
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
                    <div>
                      <span className="font-semibold">Code:</span> {course.code}
                    </div>
                    <div>
                      <span className="font-semibold">Durée:</span> {course.total_hours} heures
                    </div>
                    <div>
                      <span className="font-semibold">Période:</span> {course.duration_months} mois
                    </div>
                  </div>
                </div>

                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  {course.units.map((unit) => (
                    <div key={unit.id} className="bg-white p-6 rounded-lg shadow">
                      <h3 className="text-xl font-bold mb-2">
                        Unité {unit.unit_number}: {unit.title}
                      </h3>
                      <p className="text-gray-600 mb-4">{unit.description}</p>
                      <div className="mb-4">
                        <span className="font-semibold">Durée:</span> {unit.duration_hours} heures
                      </div>
                      
                      <div className="mb-4">
                        <h4 className="font-semibold mb-2">Objectifs d'apprentissage:</h4>
                        <ul className="list-disc list-inside space-y-1 text-sm">
                          {unit.learning_expectations.map((expectation, idx) => (
                            <li key={idx}>{expectation}</li>
                          ))}
                        </ul>
                      </div>

                      <div>
                        <h4 className="font-semibold mb-2">Leçons ({unit.lessons.length}):</h4>
                        <div className="space-y-2">
                          {unit.lessons.map((lesson) => (
                            <div key={lesson.id} className="bg-gray-50 p-3 rounded">
                              <div className="font-medium">{lesson.title}</div>
                              <div className="text-sm text-gray-600">
                                {lesson.duration_hours}h - {lesson.activities.length} activité(s)
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <div className="bg-white p-8 rounded-lg shadow text-center">
                <h3 className="text-xl font-semibold mb-4">Aucun curriculum disponible</h3>
                <p className="text-gray-600">
                  {user.role === 'admin' || user.role === 'teacher' 
                    ? "Initialisez le curriculum ICD201 depuis l'onglet Vue d'ensemble."
                    : "Contactez votre enseignant pour accéder au curriculum."
                  }
                </p>
              </div>
            )}
          </div>
        )}

        {activeTab === 'resources' && (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {resources.map((resource) => (
              <div key={resource.id} className="bg-white p-6 rounded-lg shadow">
                <h3 className="text-lg font-semibold mb-2">{resource.name}</h3>
                <p className="text-gray-600 mb-4">{resource.description}</p>
                <div className="space-y-2 text-sm">
                  <div>
                    <span className="font-semibold">Type:</span> {resource.type}
                  </div>
                  <div>
                    <span className="font-semibold">Disponible:</span> 
                    <span className={`ml-1 ${resource.available_quantity > 0 ? 'text-green-600' : 'text-red-600'}`}>
                      {resource.available_quantity}/{resource.total_quantity}
                    </span>
                  </div>
                  {resource.specifications && (
                    <div>
                      <span className="font-semibold">Spécifications:</span>
                      <div className="text-gray-600">{resource.specifications}</div>
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}

        {activeTab === 'progress' && (
          <div>
            {user.role === 'student' ? (
              <div className="bg-white p-6 rounded-lg shadow">
                <h3 className="text-xl font-semibold mb-4">Mon Progrès</h3>
                {progress.length > 0 ? (
                  <div className="space-y-4">
                    {progress.map((item) => (
                      <div key={item.id} className="flex items-center justify-between p-3 bg-gray-50 rounded">
                        <div>
                          <div className="font-medium">Activité: {item.activity_id || 'Général'}</div>
                          <div className="text-sm text-gray-600">
                            Unité: {item.unit_id} | Leçon: {item.lesson_id}
                          </div>
                        </div>
                        <div className="flex items-center space-x-2">
                          {item.completed ? (
                            <span className="bg-green-100 text-green-800 px-2 py-1 rounded text-sm">
                              Terminé
                            </span>
                          ) : (
                            <span className="bg-yellow-100 text-yellow-800 px-2 py-1 rounded text-sm">
                              En cours
                            </span>
                          )}
                          {item.grade && (
                            <span className="font-semibold">{item.grade}%</span>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-gray-600">Aucun progrès enregistré pour le moment.</p>
                )}
              </div>
            ) : (
              <div className="bg-white p-6 rounded-lg shadow">
                <h3 className="text-xl font-semibold mb-4">Suivi des Étudiants</h3>
                <p className="text-gray-600">
                  Fonctionnalité de suivi des étudiants en développement...
                </p>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

// Protected route component
function ProtectedRoute({ children }) {
  const { user, loading } = useAuth();
  
  if (loading) {
    return (
      <div className="min-h-screen bg-gray-100 flex items-center justify-center">
        <div className="text-xl">Chargement...</div>
      </div>
    );
  }
  
  return user ? children : <Navigate to="/login" />;
}

// Main App component
function App() {
  return (
    <div className="App">
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/login" element={<LoginRoute />} />
            <Route path="/" element={
              <ProtectedRoute>
                <Dashboard />
              </ProtectedRoute>
            } />
            <Route path="*" element={<Navigate to="/" />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </div>
  );
}

// Login route component that redirects if already logged in
function LoginRoute() {
  const { user, loading } = useAuth();
  
  if (loading) {
    return (
      <div className="min-h-screen bg-gray-100 flex items-center justify-center">
        <div className="text-xl">Chargement...</div>
      </div>
    );
  }
  
  return user ? <Navigate to="/" /> : <Login />;
}

export default App;