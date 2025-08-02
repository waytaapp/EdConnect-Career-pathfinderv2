import React, { useState, useEffect, useContext, createContext } from "react";
import "./App.css";
import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Auth Context
const AuthContext = createContext();

// Auth Provider
const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [sessionToken, setSessionToken] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    // Check if user is returning from auth
    const hash = window.location.hash;
    if (hash.includes('session_id=')) {
      const sessionId = hash.split('session_id=')[1];
      handleAuthCallback(sessionId);
    }

    // Check for existing session
    const savedToken = localStorage.getItem('session_token');
    if (savedToken) {
      setSessionToken(savedToken);
    }
  }, []);

  const handleAuthCallback = async (sessionId) => {
    setLoading(true);
    try {
      const response = await axios.post(`${API}/auth/login`, {
        session_id: sessionId
      });

      if (response.data.success) {
        setUser(response.data.user);
        setSessionToken(response.data.session_token);
        localStorage.setItem('session_token', response.data.session_token);
        window.location.hash = '';
      }
    } catch (error) {
      console.error('Auth failed:', error);
    } finally {
      setLoading(false);
    }
  };

  const login = () => {
    const currentUrl = window.location.href.split('#')[0];
    window.location.href = `https://auth.emergentagent.com/?redirect=${encodeURIComponent(currentUrl)}`;
  };

  const logout = () => {
    setUser(null);
    setSessionToken(null);
    localStorage.removeItem('session_token');
  };

  return (
    <AuthContext.Provider value={{
      user, sessionToken, login, logout, loading
    }}>
      {children}
    </AuthContext.Provider>
  );
};

const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within AuthProvider');
  }
  return context;
};

// Components
const Header = () => {
  const { user, login, logout } = useAuth();

  return (
    <header className="bg-gradient-to-r from-blue-600 to-purple-700 text-white shadow-lg">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between items-center py-6">
          <div className="flex items-center">
            <h1 className="text-3xl font-bold">SA Career Match</h1>
            <span className="ml-4 text-sm bg-white/20 px-3 py-1 rounded-full">
              Grade 11 & 12 Career Guidance
            </span>
          </div>
          <div className="flex items-center space-x-4">
            {user ? (
              <div className="flex items-center space-x-4">
                <span className="text-sm">Welcome, {user.name}</span>
                <button
                  onClick={logout}
                  className="bg-white/20 hover:bg-white/30 px-4 py-2 rounded-lg transition-colors"
                >
                  Sign Out
                </button>
              </div>
            ) : (
              <button
                onClick={login}
                className="bg-white text-blue-600 hover:bg-gray-100 px-6 py-2 rounded-lg font-semibold transition-colors"
              >
                Sign In / Register
              </button>
            )}
          </div>
        </div>
      </div>
    </header>
  );
};

const WelcomeSection = () => (
  <div className="text-center py-16 bg-gradient-to-br from-blue-50 to-purple-50">
    <div className="max-w-4xl mx-auto px-4">
      <h2 className="text-5xl font-bold text-gray-800 mb-6">
        Find Your Perfect Career Path
      </h2>
      <p className="text-xl text-gray-600 mb-8 max-w-3xl mx-auto">
        Discover ideal careers based on your subjects, marks, and interests. 
        Get matched with South African universities and programs that fit your profile.
      </p>
      <div className="grid md:grid-cols-3 gap-8 mt-12">
        <div className="bg-white p-6 rounded-xl shadow-lg">
          <div className="text-4xl mb-4">🎯</div>
          <h3 className="text-xl font-semibold mb-2">Smart Matching</h3>
          <p className="text-gray-600">AI-powered career matching based on your academic profile</p>
        </div>
        <div className="bg-white p-6 rounded-xl shadow-lg">
          <div className="text-4xl mb-4">🏛️</div>
          <h3 className="text-xl font-semibold mb-2">University Search</h3>
          <p className="text-gray-600">Find qualifying programs at top SA universities</p>
        </div>
        <div className="bg-white p-6 rounded-xl shadow-lg">
          <div className="text-4xl mb-4">📊</div>
          <h3 className="text-xl font-semibold mb-2">APS Calculator</h3>
          <p className="text-gray-600">Calculate your Admission Point Score automatically</p>
        </div>
      </div>
    </div>
  </div>
);

const CareerQuiz = ({ onResults }) => {
  const { sessionToken } = useAuth();
  const [currentStep, setCurrentStep] = useState(1);
  const [formData, setFormData] = useState({
    subjects: [],
    interests: [],
    career_aspirations: '',
    learning_style: '',
    preferred_study_location: ''
  });
  const [loading, setLoading] = useState(false);

  const saSubjects = [
    'Mathematics', 'Physical Sciences', 'Life Sciences', 'English', 
    'Afrikaans', 'Accounting', 'Business Studies', 'Economics',
    'History', 'Geography', 'Information Technology', 'Consumer Studies',
    'Tourism', 'Life Orientation', 'Visual Arts', 'Music', 'Dramatic Arts'
  ];

  const interestOptions = [
    'Problem Solving', 'Helping Others', 'Technology', 'Science', 'Business',
    'Arts & Creativity', 'Sports & Fitness', 'Environment', 'Healthcare',
    'Education', 'Law & Justice', 'Engineering', 'Finance', 'Media'
  ];

  const learningStyles = [
    'Visual Learner', 'Auditory Learner', 'Kinesthetic Learner', 'Mixed'
  ];

  const studyLocations = [
    'Western Cape', 'Gauteng', 'KwaZulu-Natal', 'Eastern Cape', 
    'Free State', 'North West', 'Limpopo', 'Mpumalanga', 'Northern Cape', 'Any'
  ];

  const updateSubject = (subject, mark, level = 'Higher Grade') => {
    const updated = formData.subjects.filter(s => s.subject !== subject);
    if (mark > 0) {
      updated.push({ subject, mark: parseInt(mark), level });
    }
    setFormData({ ...formData, subjects: updated });
  };

  const toggleInterest = (interest) => {
    const interests = formData.interests.includes(interest)
      ? formData.interests.filter(i => i !== interest)
      : [...formData.interests, interest];
    setFormData({ ...formData, interests });
  };

  const submitQuiz = async () => {
    setLoading(true);
    try {
      const response = await axios.post(`${API}/quiz/submit`, formData, {
        headers: { 'X-Session-Token': sessionToken }
      });

      if (response.data.success) {
        onResults(response.data);
      }
    } catch (error) {
      console.error('Quiz submission failed:', error);
      alert('Failed to submit quiz. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const renderStep = () => {
    switch (currentStep) {
      case 1:
        return (
          <div className="space-y-6">
            <h3 className="text-2xl font-semibold mb-4">Step 1: Your Subjects & Marks</h3>
            <p className="text-gray-600 mb-6">Enter your current subjects and marks (as percentages)</p>
            <div className="grid md:grid-cols-2 gap-4">
              {saSubjects.map(subject => (
                <div key={subject} className="bg-white p-4 rounded-lg border">
                  <label className="block text-sm font-medium mb-2">{subject}</label>
                  <div className="flex space-x-2">
                    <input
                      type="number"
                      placeholder="Mark %"
                      min="0"
                      max="100"
                      className="flex-1 p-2 border rounded-md"
                      onChange={(e) => updateSubject(subject, e.target.value)}
                    />
                    <select
                      className="p-2 border rounded-md"
                      onChange={(e) => {
                        const currentSubject = formData.subjects.find(s => s.subject === subject);
                        if (currentSubject) {
                          updateSubject(subject, currentSubject.mark, e.target.value);
                        }
                      }}
                    >
                      <option value="Higher Grade">HG</option>
                      <option value="Standard Grade">SG</option>
                    </select>
                  </div>
                </div>
              ))}
            </div>
          </div>
        );

      case 2:
        return (
          <div className="space-y-6">
            <h3 className="text-2xl font-semibold mb-4">Step 2: Your Interests</h3>
            <p className="text-gray-600 mb-6">Select all areas that interest you</p>
            <div className="grid md:grid-cols-3 gap-4">
              {interestOptions.map(interest => (
                <label
                  key={interest}
                  className={`p-4 rounded-lg border cursor-pointer transition-colors ${
                    formData.interests.includes(interest)
                      ? 'bg-blue-50 border-blue-300'
                      : 'bg-white border-gray-300 hover:bg-gray-50'
                  }`}
                >
                  <input
                    type="checkbox"
                    checked={formData.interests.includes(interest)}
                    onChange={() => toggleInterest(interest)}
                    className="sr-only"
                  />
                  <span className="font-medium">{interest}</span>
                </label>
              ))}
            </div>
          </div>
        );

      case 3:
        return (
          <div className="space-y-6">
            <h3 className="text-2xl font-semibold mb-4">Step 3: Preferences</h3>
            
            <div>
              <label className="block text-sm font-medium mb-2">Career Aspirations (Optional)</label>
              <input
                type="text"
                placeholder="What career do you dream of?"
                value={formData.career_aspirations}
                onChange={(e) => setFormData({ ...formData, career_aspirations: e.target.value })}
                className="w-full p-3 border rounded-lg"
              />
            </div>

            <div>
              <label className="block text-sm font-medium mb-2">Learning Style</label>
              <select
                value={formData.learning_style}
                onChange={(e) => setFormData({ ...formData, learning_style: e.target.value })}
                className="w-full p-3 border rounded-lg"
              >
                <option value="">Select learning style</option>
                {learningStyles.map(style => (
                  <option key={style} value={style}>{style}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium mb-2">Preferred Study Location</label>
              <select
                value={formData.preferred_study_location}
                onChange={(e) => setFormData({ ...formData, preferred_study_location: e.target.value })}
                className="w-full p-3 border rounded-lg"
              >
                <option value="">Select province</option>
                {studyLocations.map(location => (
                  <option key={location} value={location}>{location}</option>
                ))}
              </select>
            </div>
          </div>
        );

      default:
        return null;
    }
  };

  return (
    <div className="max-w-4xl mx-auto bg-gray-50 p-8 rounded-xl">
      <div className="mb-8">
        <div className="flex justify-between mb-4">
          {[1, 2, 3].map(step => (
            <div
              key={step}
              className={`w-1/3 h-2 rounded-full mx-1 ${
                step <= currentStep ? 'bg-blue-500' : 'bg-gray-200'
              }`}
            />
          ))}
        </div>
        <p className="text-sm text-gray-500">Step {currentStep} of 3</p>
      </div>

      {renderStep()}

      <div className="flex justify-between mt-8">
        <button
          onClick={() => setCurrentStep(Math.max(1, currentStep - 1))}
          disabled={currentStep === 1}
          className="px-6 py-2 bg-gray-300 text-gray-700 rounded-lg disabled:opacity-50"
        >
          Previous
        </button>

        {currentStep < 3 ? (
          <button
            onClick={() => setCurrentStep(currentStep + 1)}
            disabled={currentStep === 1 && formData.subjects.length === 0}
            className="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50"
          >
            Next
          </button>
        ) : (
          <button
            onClick={submitQuiz}
            disabled={loading || formData.subjects.length === 0}
            className="px-6 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-50"
          >
            {loading ? 'Processing...' : 'Get My Career Matches'}
          </button>
        )}
      </div>
    </div>
  );
};

const CareerResults = ({ results, onBackToQuiz }) => {
  const { sessionToken } = useAuth();
  const [history, setHistory] = useState([]);

  useEffect(() => {
    loadHistory();
  }, []);

  const loadHistory = async () => {
    try {
      const response = await axios.get(`${API}/quiz/history`, {
        headers: { 'X-Session-Token': sessionToken }
      });
      if (response.data.success) {
        setHistory(response.data.quiz_history);
      }
    } catch (error) {
      console.error('Failed to load history:', error);
    }
  };

  return (
    <div className="space-y-8">
      {/* APS Score */}
      <div className="bg-gradient-to-r from-green-500 to-blue-500 text-white p-6 rounded-xl">
        <h3 className="text-2xl font-semibold mb-2">Your APS Score</h3>
        <div className="text-4xl font-bold">{results.aps_score}</div>
        <p className="text-green-100 mt-2">
          Admission Point Score calculated based on your subjects and marks
        </p>
      </div>

      {/* Career Matches */}
      <div>
        <h3 className="text-2xl font-semibold mb-6">Your Career Matches</h3>
        <div className="space-y-6">
          {results.career_matches.map((match, index) => (
            <div key={index} className="bg-white p-6 rounded-xl shadow-lg border-l-4 border-blue-500">
              <div className="flex justify-between items-start mb-4">
                <div>
                  <h4 className="text-xl font-semibold text-gray-800">{match.career_name}</h4>
                  <p className="text-sm text-gray-500">{match.sector} • {match.category}</p>
                </div>
                <div className="text-right">
                  <div className="text-2xl font-bold text-green-600">{Math.round(match.match_score)}%</div>
                  <p className="text-sm text-gray-500">Match Score</p>
                </div>
              </div>

              <p className="text-gray-700 mb-4">{match.description}</p>

              <div className="grid md:grid-cols-2 gap-4 mb-4">
                <div>
                  <h5 className="font-semibold text-green-600 mb-2">✅ Subjects You Have</h5>
                  <ul className="text-sm space-y-1">
                    {match.subjects_met.map((subject, i) => (
                      <li key={i} className="text-green-700">• {subject}</li>
                    ))}
                  </ul>
                </div>

                {match.subjects_needed.length > 0 && (
                  <div>
                    <h5 className="font-semibold text-orange-600 mb-2">⚠️ Missing Subjects</h5>
                    <ul className="text-sm space-y-1">
                      {match.subjects_needed.map((subject, i) => (
                        <li key={i} className="text-orange-700">• {subject}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>

              {match.shortfalls.length > 0 && (
                <div className="mb-4">
                  <h5 className="font-semibold text-red-600 mb-2">🎯 Areas for Improvement</h5>
                  <ul className="text-sm space-y-1">
                    {match.shortfalls.map((shortfall, i) => (
                      <li key={i} className="text-red-700">• {shortfall}</li>
                    ))}
                  </ul>
                </div>
              )}

              <div className="flex justify-between items-center pt-4 border-t">
                <div>
                  <span className={`px-3 py-1 rounded-full text-sm ${
                    match.meets_aps 
                      ? 'bg-green-100 text-green-800' 
                      : 'bg-red-100 text-red-800'
                  }`}>
                    APS: {match.aps_score} {match.meets_aps ? '✅' : '❌'}
                  </span>
                </div>
                <div className="text-sm text-gray-600">
                  Available at: {match.universities.join(', ')}
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* AI Recommendations */}
      <div className="bg-purple-50 p-6 rounded-xl border border-purple-200">
        <h3 className="text-2xl font-semibold mb-4 text-purple-800">🤖 AI Career Advisor</h3>
        <div className="text-gray-700 whitespace-pre-line">{results.ai_recommendations}</div>
      </div>

      <div className="text-center">
        <button
          onClick={onBackToQuiz}
          className="px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
        >
          Take Quiz Again
        </button>
      </div>
    </div>
  );
};

const Dashboard = () => {
  const { user, sessionToken } = useAuth();
  const [showQuiz, setShowQuiz] = useState(true);
  const [quizResults, setQuizResults] = useState(null);

  const handleQuizResults = (results) => {
    setQuizResults(results);
    setShowQuiz(false);
  };

  const handleBackToQuiz = () => {
    setShowQuiz(true);
    setQuizResults(null);
  };

  if (!user || !sessionToken) {
    return <WelcomeSection />;
  }

  return (
    <div className="max-w-7xl mx-auto px-4 py-8">
      {showQuiz ? (
        <div className="space-y-8">
          <div className="text-center">
            <h2 className="text-3xl font-bold text-gray-800 mb-4">
              Career Matching Quiz
            </h2>
            <p className="text-lg text-gray-600">
              Answer a few questions to discover your ideal career path
            </p>
          </div>
          <CareerQuiz onResults={handleQuizResults} />
        </div>
      ) : (
        <div className="space-y-8">
          <div className="text-center">
            <h2 className="text-3xl font-bold text-gray-800 mb-4">
              Your Career Match Results
            </h2>
          </div>
          <CareerResults results={quizResults} onBackToQuiz={handleBackToQuiz} />
        </div>
      )}
    </div>
  );
};

function App() {
  return (
    <AuthProvider>
      <div className="App min-h-screen bg-gray-100">
        <Header />
        <main>
          <Dashboard />
        </main>
        <footer className="bg-gray-800 text-white text-center py-8 mt-16">
          <p>&copy; 2025 SA Career Match. Empowering South African students to find their perfect career path.</p>
        </footer>
      </div>
    </AuthProvider>
  );
}

export default App;