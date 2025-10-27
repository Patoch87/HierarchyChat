import React, { useState, useEffect } from "react";
import "./App.css";
import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function App() {
  // États pour les critères de recherche
  const [searchCriteria, setSearchCriteria] = useState({
    // Basic company info
    company_name: "",
    duns: "",
    legal_name: "",
    trade_name: "",
    
    // Address information
    address: "",
    street_address: "",
    city: "",
    state: "",
    postal_code: "",
    country: "",
    
    // Contact information
    national_id: "",
    phone: "",
    website: "",
    email: "",
    
    // Business characteristics
    industry: "",
    business_type: "",
    employee_count_min: "",
    employee_count_max: "",
    annual_revenue_min: "",
    annual_revenue_max: "",
    year_started_min: "",
    year_started_max: "",
    operating_status: "",
    stock_exchange: ""
  });
  
  const [searchResults, setSearchResults] = useState([]);
  const [selectedCompany, setSelectedCompany] = useState(null);
  const [cachedCompanies, setCachedCompanies] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [activeTab, setActiveTab] = useState("search");
  const [showAdvancedSearch, setShowAdvancedSearch] = useState(false);

  useEffect(() => {
    fetchCachedCompanies();
  }, []);

  const fetchCachedCompanies = async () => {
    try {
      const response = await axios.get(`${API}/cached-companies`);
      setCachedCompanies(response.data);
    } catch (error) {
      console.error("Error fetching cached companies:", error);
    }
  };

  const handleInputChange = (field, value) => {
    setSearchCriteria(prev => ({
      ...prev,
      [field]: value
    }));
  };

  const handleUnifiedSearch = async () => {
    // Vérifier qu'au moins un critère est rempli
    const hasSearchCriteria = Object.values(searchCriteria).some(value => value && value.trim() !== "");
    
    if (!hasSearchCriteria) {
      setError("Veuillez remplir au moins un critère de recherche");
      return;
    }

    setLoading(true);
    setError("");
    setSearchResults([]);
    setSelectedCompany(null);

    try {
      const response = await axios.post(`${API}/unified-search`, searchCriteria);
      setSearchResults(response.data.results);
      
      if (response.data.results.length === 0) {
        setError("Aucune entreprise trouvée avec ces critères");
      } else {
        fetchCachedCompanies(); // Refresh cached list
      }
    } catch (error) {
      if (error.response?.status === 400) {
        setError(error.response.data.detail);
      } else {
        setError("Erreur lors de la recherche : " + (error.response?.data?.detail || error.message));
      }
    } finally {
      setLoading(false);
    }
  };

  const handleSelectCompany = (company) => {
    setSelectedCompany(company);
    setSearchCriteria({
      // Basic company info
      company_name: company.company_name || "",
      duns: company.duns || "",
      legal_name: company.legal_name || "",
      trade_name: "",
      
      // Address information
      address: company.address ? `${company.address.street || ""} ${company.address.city || ""}`.trim() : "",
      street_address: company.address?.street || "",
      city: company.address?.city || "",
      state: company.address?.state || "",
      postal_code: company.address?.postal_code || "",
      country: company.address?.country || "",
      
      // Contact information
      national_id: "",
      phone: company.phone || "",
      website: company.website || "",
      email: company.email || "",
      
      // Business characteristics
      industry: company.industry || "",
      business_type: company.business_type || "",
      employee_count_min: "",
      employee_count_max: "",
      annual_revenue_min: "",
      annual_revenue_max: "",
      year_started_min: "",
      year_started_max: "",
      operating_status: company.operating_status || company.status || "",
      stock_exchange: company.stock_exchange || ""
    });
  };

  const clearSearch = () => {
    setSearchCriteria({
      // Basic company info
      company_name: "",
      duns: "",
      legal_name: "",
      trade_name: "",
      
      // Address information
      address: "",
      street_address: "",
      city: "",
      state: "",
      postal_code: "",
      country: "",
      
      // Contact information
      national_id: "",
      phone: "",
      website: "",
      email: "",
      
      // Business characteristics
      industry: "",
      business_type: "",
      employee_count_min: "",
      employee_count_max: "",
      annual_revenue_min: "",
      annual_revenue_max: "",
      year_started_min: "",
      year_started_max: "",
      operating_status: "",
      stock_exchange: ""
    });
    setSearchResults([]);
    setSelectedCompany(null);
    setError("");
  };

  const formatAddress = (address) => {
    if (!address) return "Non disponible";
    const parts = [address.street, address.city, address.state, address.postal_code, address.country]
      .filter(part => part && part.trim() !== "");
    return parts.length > 0 ? parts.join(", ") : "Non disponible";
  };

  const formatCurrency = (value) => {
    if (!value || value === "N/A") return "Non disponible";
    return value;
  };

  const getRankingBadge = (rankingInfo) => {
    if (!rankingInfo) return null;
    
    const { confidence_code, match_quality } = rankingInfo;
    
    let badgeColor = "bg-gray-100 text-gray-800";
    let icon = "⭐";
    
    if (confidence_code >= 9) {
      badgeColor = "bg-green-100 text-green-800";
      icon = "🏆";
    } else if (confidence_code >= 8) {
      badgeColor = "bg-blue-100 text-blue-800"; 
      icon = "⭐";
    } else if (confidence_code >= 6) {
      badgeColor = "bg-yellow-100 text-yellow-800";
      icon = "⚡";
    } else {
      badgeColor = "bg-gray-100 text-gray-800";
      icon = "📋";
    }
    
    return (
      <div className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${badgeColor} ml-2`}>
        <span className="mr-1">{icon}</span>
        Score: {confidence_code}/10
      </div>
    );
  };

  const getSearchCriteriaText = (criteria) => {
    if (!criteria) return "";
    const parts = [];
    Object.entries(criteria).forEach(([key, value]) => {
      if (value) {
        const labels = {
          company_name: "Nom",
          duns: "DUNS",
          legal_name: "Nom légal",
          trade_name: "Nom commercial",
          address: "Adresse",
          street_address: "Rue",
          city: "Ville",
          state: "État/Région",
          postal_code: "Code postal",
          country: "Pays",
          national_id: "ID National",
          phone: "Téléphone",
          website: "Site web",
          email: "Email",
          industry: "Secteur",
          business_type: "Type d'entreprise",
          employee_count_min: "Employés min",
          employee_count_max: "Employés max",
          year_started_min: "Année min",
          year_started_max: "Année max",
          operating_status: "Statut",
          stock_exchange: "Bourse"
        };
        parts.push(`${labels[key] || key}: ${value}`);
      }
    });
    return parts.slice(0, 3).join(", ") + (parts.length > 3 ? "..." : "");
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-6">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <h1 className="text-2xl font-bold text-gray-900">
                  Recherche Business Partners D&B
                </h1>
              </div>
            </div>
            <div className="text-sm text-gray-500">
              Recherche unifiée - Powered by D&B Direct Plus API
            </div>
          </div>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Navigation Tabs */}
        <div className="flex space-x-1 bg-gray-100 p-1 rounded-lg mb-8">
          <button
            onClick={() => setActiveTab("search")}
            className={`flex-1 py-2 px-4 rounded-md text-sm font-medium transition-colors ${
              activeTab === "search"
                ? "bg-white text-blue-700 shadow"
                : "text-gray-500 hover:text-gray-700"
            }`}
          >
            Recherche Unifiée
          </button>
          <button
            onClick={() => setActiveTab("cached")}
            className={`flex-1 py-2 px-4 rounded-md text-sm font-medium transition-colors ${
              activeTab === "cached"
                ? "bg-white text-blue-700 shadow"
                : "text-gray-500 hover:text-gray-700"
            }`}
          >
            Historique ({cachedCompanies.length})
          </button>
        </div>

        {/* Enhanced Unified Search Form */}
        {activeTab === "search" && (
          <div className="bg-white rounded-lg shadow p-6 mb-8">
            <div className="flex justify-between items-center mb-6">
              <h2 className="text-lg font-medium text-gray-900">
                Recherche Multi-Critères
              </h2>
              <div className="flex space-x-3">
                <button
                  onClick={() => setShowAdvancedSearch(!showAdvancedSearch)}
                  className="px-4 py-2 text-sm text-blue-600 hover:text-blue-800 border border-blue-300 rounded-md hover:bg-blue-50 transition-colors"
                >
                  {showAdvancedSearch ? "Masquer les options avancées" : "Afficher les options avancées"}
                </button>
                <button
                  onClick={clearSearch}
                  className="px-4 py-2 text-sm text-gray-600 hover:text-gray-800 border border-gray-300 rounded-md hover:bg-gray-50 transition-colors"
                >
                  Effacer
                </button>
              </div>
            </div>
            
            {/* Basic Search Fields */}
            <div className="mb-8">
              <h3 className="text-md font-medium text-gray-800 mb-4">🔍 Recherche de base</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Nom de l'entreprise
                  </label>
                  <input
                    type="text"
                    value={searchCriteria.company_name}
                    onChange={(e) => handleInputChange("company_name", e.target.value)}
                    placeholder="Ex: Apple, Microsoft..."
                    className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Numéro DUNS
                  </label>
                  <input
                    type="text"
                    value={searchCriteria.duns}
                    onChange={(e) => handleInputChange("duns", e.target.value)}
                    placeholder="9 chiffres (ex: 804735132)"
                    className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    maxLength="9"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Ville
                  </label>
                  <input
                    type="text"
                    value={searchCriteria.city}
                    onChange={(e) => handleInputChange("city", e.target.value)}
                    placeholder="Ex: Paris, New York..."
                    className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Pays
                  </label>
                  <input
                    type="text"
                    value={searchCriteria.country}
                    onChange={(e) => handleInputChange("country", e.target.value)}
                    placeholder="Ex: France, United States..."
                    className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Secteur d'activité
                  </label>
                  <input
                    type="text"
                    value={searchCriteria.industry}
                    onChange={(e) => handleInputChange("industry", e.target.value)}
                    placeholder="Ex: Software, Manufacturing..."
                    className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Identifiant National
                  </label>
                  <input
                    type="text"
                    value={searchCriteria.national_id}
                    onChange={(e) => handleInputChange("national_id", e.target.value)}
                    placeholder="SIRET, EIN, etc..."
                    className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  />
                </div>
              </div>
            </div>

            {/* Advanced Search Fields */}
            {showAdvancedSearch && (
              <div className="space-y-8">
                {/* Address Section */}
                <div>
                  <h3 className="text-md font-medium text-gray-800 mb-4">📍 Adresse détaillée</h3>
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2">
                        Adresse complète
                      </label>
                      <input
                        type="text"
                        value={searchCriteria.address}
                        onChange={(e) => handleInputChange("address", e.target.value)}
                        placeholder="Adresse complète"
                        className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                      />
                    </div>
                    
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2">
                        Adresse de rue
                      </label>
                      <input
                        type="text"
                        value={searchCriteria.street_address}
                        onChange={(e) => handleInputChange("street_address", e.target.value)}
                        placeholder="Ex: 1 Rue de la Paix"
                        className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                      />
                    </div>
                    
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2">
                        État/Région
                      </label>
                      <input
                        type="text"
                        value={searchCriteria.state}
                        onChange={(e) => handleInputChange("state", e.target.value)}
                        placeholder="Ex: Île-de-France, California"
                        className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                      />
                    </div>
                    
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2">
                        Code postal
                      </label>
                      <input
                        type="text"
                        value={searchCriteria.postal_code}
                        onChange={(e) => handleInputChange("postal_code", e.target.value)}
                        placeholder="Ex: 75001, 94043"
                        className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                      />
                    </div>
                  </div>
                </div>

                {/* Contact Information */}
                <div>
                  <h3 className="text-md font-medium text-gray-800 mb-4">📞 Informations de contact</h3>
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2">
                        Téléphone
                      </label>
                      <input
                        type="text"
                        value={searchCriteria.phone}
                        onChange={(e) => handleInputChange("phone", e.target.value)}
                        placeholder="+33 1 23 45 67 89"
                        className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                      />
                    </div>
                    
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2">
                        Site web
                      </label>
                      <input
                        type="text"
                        value={searchCriteria.website}
                        onChange={(e) => handleInputChange("website", e.target.value)}
                        placeholder="https://www.example.com"
                        className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                      />
                    </div>
                    
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2">
                        Email
                      </label>
                      <input
                        type="email"
                        value={searchCriteria.email}
                        onChange={(e) => handleInputChange("email", e.target.value)}
                        placeholder="contact@example.com"
                        className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                      />
                    </div>
                  </div>
                </div>

                {/* Legal Information */}
                <div>
                  <h3 className="text-md font-medium text-gray-800 mb-4">⚖️ Informations légales</h3>
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2">
                        Nom légal
                      </label>
                      <input
                        type="text"
                        value={searchCriteria.legal_name}
                        onChange={(e) => handleInputChange("legal_name", e.target.value)}
                        placeholder="Nom légal complet"
                        className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                      />
                    </div>
                    
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2">
                        Nom commercial
                      </label>
                      <input
                        type="text"
                        value={searchCriteria.trade_name}
                        onChange={(e) => handleInputChange("trade_name", e.target.value)}
                        placeholder="Nom commercial ou marque"
                        className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                      />
                    </div>
                    
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2">
                        Type d'entreprise
                      </label>
                      <select
                        value={searchCriteria.business_type}
                        onChange={(e) => handleInputChange("business_type", e.target.value)}
                        className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                      >
                        <option value="">Tous les types</option>
                        <option value="Corporation">Corporation</option>
                        <option value="Limited Liability Company">LLC</option>
                        <option value="SARL">SARL</option>
                        <option value="Private Limited Company">Private Limited</option>
                        <option value="Partnership">Partnership</option>
                        <option value="Sole Proprietorship">Sole Proprietorship</option>
                      </select>
                    </div>
                    
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2">
                        Statut opérationnel
                      </label>
                      <select
                        value={searchCriteria.operating_status}
                        onChange={(e) => handleInputChange("operating_status", e.target.value)}
                        className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                      >
                        <option value="">Tous les statuts</option>
                        <option value="Active">Actif</option>
                        <option value="Inactive">Inactif</option>
                        <option value="Suspended">Suspendu</option>
                        <option value="Dormant">En sommeil</option>
                      </select>
                    </div>
                    
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2">
                        Bourse
                      </label>
                      <select
                        value={searchCriteria.stock_exchange}
                        onChange={(e) => handleInputChange("stock_exchange", e.target.value)}
                        className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                      >
                        <option value="">Toutes les bourses</option>
                        <option value="NASDAQ">NASDAQ</option>
                        <option value="NYSE">NYSE</option>
                        <option value="EURONEXT">EURONEXT</option>
                        <option value="LSE">London Stock Exchange</option>
                        <option value="N/A">Non cotée</option>
                      </select>
                    </div>
                  </div>
                </div>

                {/* Business Metrics */}
                <div>
                  <h3 className="text-md font-medium text-gray-800 mb-4">📊 Métriques d'entreprise</h3>
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2">
                        Employés min
                      </label>
                      <input
                        type="number"
                        value={searchCriteria.employee_count_min}
                        onChange={(e) => handleInputChange("employee_count_min", e.target.value)}
                        placeholder="Ex: 100"
                        className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                      />
                    </div>
                    
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2">
                        Employés max
                      </label>
                      <input
                        type="number"
                        value={searchCriteria.employee_count_max}
                        onChange={(e) => handleInputChange("employee_count_max", e.target.value)}
                        placeholder="Ex: 10000"
                        className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                      />
                    </div>
                    
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2">
                        Année de création min
                      </label>
                      <input
                        type="number"
                        value={searchCriteria.year_started_min}
                        onChange={(e) => handleInputChange("year_started_min", e.target.value)}
                        placeholder="Ex: 1990"
                        min="1800"
                        max="2025"
                        className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                      />
                    </div>
                    
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2">
                        Année de création max
                      </label>
                      <input
                        type="number"
                        value={searchCriteria.year_started_max}
                        onChange={(e) => handleInputChange("year_started_max", e.target.value)}
                        placeholder="Ex: 2020"
                        min="1800"
                        max="2025"
                        className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                      />
                    </div>
                  </div>
                </div>
              </div>
            )}
            
            <div className="flex justify-center mt-8">
              <button
                onClick={handleUnifiedSearch}
                disabled={loading}
                className="px-8 py-3 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors font-medium"
              >
                {loading ? "Recherche en cours..." : "Lancer la recherche"}
              </button>
            </div>
          </div>
        )}

        {/* Error Display */}
        {error && (
          <div className="bg-red-50 border border-red-200 rounded-md p-4 mb-8">
            <div className="flex">
              <div className="ml-3">
                <h3 className="text-sm font-medium text-red-800">
                  Erreur
                </h3>
                <div className="mt-2 text-sm text-red-700">
                  {error}
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Search Results */}
        {activeTab === "search" && searchResults.length > 0 && (
          <div className="bg-white rounded-lg shadow mb-8">
            <div className="px-6 py-4 border-b border-gray-200">
              <h3 className="text-lg font-medium text-gray-900">
                Résultats de recherche ({searchResults.length})
              </h3>
            </div>
            <div className="divide-y divide-gray-200">
              {searchResults.map((result, index) => (
                <div key={index} className="px-6 py-4 hover:bg-gray-50 cursor-pointer"
                     onClick={() => handleSelectCompany(result)}>
                  <div className="flex justify-between items-start">
                    <div className="flex-1">
                      <h4 className="text-sm font-medium text-gray-900 flex items-center">
                        {result.company_name}
                        {result.ranking_info && getRankingBadge(result.ranking_info)}
                      </h4>
                      {result.legal_name && result.legal_name !== result.company_name && (
                        <p className="text-sm text-gray-500 mt-1">
                          Nom légal: {result.legal_name}
                        </p>
                      )}
                      <p className="text-sm text-gray-500 mt-1">
                        DUNS: {result.duns}
                      </p>
                      <p className="text-sm text-gray-500">
                        {result.address && result.address.city && result.address.country ? 
                          `${result.address.city}, ${result.address.country}` : 
                          "Localisation non disponible"}
                      </p>
                      {result.registration_numbers && result.registration_numbers.length > 0 && (
                        <div className="mt-2">
                          <p className="text-xs text-gray-600">
                            <span className="font-medium">Enregistrements:</span>
                            {result.registration_numbers.slice(0, 2).map((reg, idx) => (
                              <span key={idx} className="ml-1">
                                {reg.type.replace(/\s*\([^)]*\)/, '')} {reg.number}
                                {idx < Math.min(result.registration_numbers.length, 2) - 1 && ', '}
                              </span>
                            ))}
                            {result.registration_numbers.length > 2 && (
                              <span className="ml-1 text-blue-600">
                                +{result.registration_numbers.length - 2} autres
                              </span>
                            )}
                          </p>
                        </div>
                      )}
                      {result.search_criteria && (
                        <p className="text-xs text-blue-600 mt-1">
                          Trouvé par: {getSearchCriteriaText(result.search_criteria)}
                        </p>
                      )}
                    </div>
                    <button className="ml-4 px-3 py-1 bg-blue-100 text-blue-700 rounded-full text-xs hover:bg-blue-200 transition-colors">
                      Voir détails
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Selected Company Details - D&B Style */}
        {selectedCompany && (
          <div className="bg-white rounded-lg shadow mb-8">
            <div className="px-6 py-4 border-b border-gray-200 bg-blue-600 text-white">
              <h3 className="text-xl font-semibold flex items-center">
                {selectedCompany.company_name}
                {selectedCompany.ranking_info && (
                  <span className="ml-4 px-3 py-1 bg-white bg-opacity-20 rounded-full text-sm">
                    Score: {selectedCompany.ranking_info.confidence_code}/10
                  </span>
                )}
              </h3>
              {selectedCompany.legal_name && selectedCompany.legal_name !== selectedCompany.company_name && (
                <p className="text-blue-100 mt-1">
                  Nom légal: {selectedCompany.legal_name}
                </p>
              )}
            </div>
            
            <div className="px-6 py-6">
              {/* Section Identification - D&B Style */}
              <div className="mb-8">
                <div className="bg-blue-500 text-white px-4 py-2 rounded-t-md">
                  <h4 className="font-semibold">🆔 Identification</h4>
                </div>
                <div className="border border-blue-500 border-t-0 rounded-b-md p-4 bg-blue-50">
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    {/* Colonne gauche */}
                    <div>
                      <div className="mb-4">
                        <h5 className="font-medium text-gray-900 mb-2">Adresse physique</h5>
                        <div className="text-sm text-gray-700">
                          <p className="font-medium">{selectedCompany.company_name}</p>
                          {selectedCompany.address && (
                            <>
                              {selectedCompany.address.street && <p>{selectedCompany.address.street}</p>}
                              <p>
                                {selectedCompany.address.postal_code && `${selectedCompany.address.postal_code} `}
                                {selectedCompany.address.city}
                                {selectedCompany.address.state && `, ${selectedCompany.address.state}`}
                              </p>
                              {selectedCompany.address.country && <p className="font-medium">{selectedCompany.address.country}</p>}
                            </>
                          )}
                        </div>
                      </div>
                      
                      {selectedCompany.address && selectedCompany.address.country && (
                        <div className="mb-4">
                          <h5 className="font-medium text-gray-900 mb-2">Continent</h5>
                          <p className="text-sm text-blue-600 underline cursor-pointer">
                            {selectedCompany.address.country.includes('United States') ? 'Amérique du Nord' :
                             selectedCompany.address.country.includes('France') ? 'Europe' :
                             selectedCompany.address.country.includes('Sweden') ? 'Europe' :
                             selectedCompany.address.country.includes('India') ? 'Asie' : 'Non spécifié'}
                          </p>
                        </div>
                      )}
                    </div>
                    
                    {/* Colonne droite */}
                    <div>
                      <div className="mb-4">
                        <h5 className="font-medium text-gray-900 mb-2">Numéro D-U-N-S®</h5>
                        <p className="text-sm font-medium text-blue-600">{selectedCompany.duns}</p>
                      </div>
                      
                      {selectedCompany.phone && (
                        <div className="mb-4">
                          <h5 className="font-medium text-gray-900 mb-2">Indicateur Téléphonique International</h5>
                          <div className="text-sm">
                            <p><span className="font-medium">Téléphone:</span> {selectedCompany.phone}</p>
                          </div>
                        </div>
                      )}
                      
                      {selectedCompany.business_type && (
                        <div className="mb-4">
                          <h5 className="font-medium text-gray-900 mb-2">Forme juridique</h5>
                          <p className="text-sm">{selectedCompany.business_type}</p>
                        </div>
                      )}
                    </div>
                  </div>
                  
                  {/* Ligne séparée pour les adresses */}
                  <div className="border-t pt-4 mt-4">
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                      <div>
                        <h5 className="font-medium text-gray-900 mb-2">Adresse légale</h5>
                        <p className="text-sm text-gray-600">
                          {selectedCompany.address ? "Identique à l'adresse physique" : "Non disponible"}
                        </p>
                      </div>
                      <div>
                        <h5 className="font-medium text-gray-900 mb-2">Adresse postale</h5>
                        <p className="text-sm text-gray-600">Non spécifiée</p>
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              {/* Section Indicateurs Marketing - D&B Style */}
              <div className="mb-8">
                <div className="bg-blue-500 text-white px-4 py-2 rounded-t-md">
                  <h4 className="font-semibold">📊 Indicateurs</h4>
                </div>
                <div className="border border-blue-500 border-t-0 rounded-b-md p-4 bg-blue-50">
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6 text-sm">
                    <div>
                      <p><span className="font-medium">Indicateur de marketabilité:</span> 
                        <span className="ml-2">{selectedCompany.status === "Active" ? "Yes" : "No"}</span>
                      </p>
                    </div>
                    <div>
                      <p><span className="font-medium">Active/Inactive:</span> 
                        <span className="ml-2 text-green-600 font-medium">{selectedCompany.status || "Active"}</span>
                      </p>
                    </div>
                    <div>
                      <p><span className="font-medium">N'habite pas à l'adresse indiquée:</span> 
                        <span className="ml-2">No</span>
                      </p>
                    </div>
                    <div>
                      <p><span className="font-medium">Se retirer de la liste de diffusion de marketing direct:</span> 
                        <span className="ml-2">No</span>
                      </p>
                    </div>
                  </div>
                </div>
              </div>

              {/* Section Numéros d'enregistrement - D&B Style */}
              {selectedCompany.registration_numbers && selectedCompany.registration_numbers.length > 0 && (
                <div className="mb-8">
                  <div className="bg-blue-500 text-white px-4 py-2 rounded-t-md">
                    <h4 className="font-semibold">📋 Numéros d'enregistrement</h4>
                  </div>
                  <div className="border border-blue-500 border-t-0 rounded-b-md p-4 bg-blue-50">
                    <div className="space-y-3">
                      {selectedCompany.registration_numbers.map((reg, index) => (
                        <div key={index} className="border-b border-blue-200 pb-3 last:border-b-0 last:pb-0">
                          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
                            <div>
                              <p><span className="font-medium text-gray-900">Numéro:</span> 
                                <span className="ml-2 font-mono text-blue-700">{reg.number}</span>
                                {reg.is_preferred && (
                                  <span className="ml-2 px-2 py-1 bg-green-100 text-green-800 text-xs rounded-full">Préféré</span>
                                )}
                              </p>
                            </div>
                            <div>
                              <p><span className="font-medium text-gray-900">Type:</span> 
                                <span className="ml-2">{reg.type}</span>
                              </p>
                            </div>
                            {reg.class && (
                              <div>
                                <p><span className="font-medium text-gray-900">Classe:</span> 
                                  <span className="ml-2">{reg.class}</span>
                                </p>
                              </div>
                            )}
                            {reg.location && (
                              <div>
                                <p><span className="font-medium text-gray-900">Localisation:</span> 
                                  <span className="ml-2">{reg.location}</span>
                                </p>
                              </div>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}

              {/* Section Chiffres clés et activité - D&B Style */}
              {(selectedCompany.industry || selectedCompany.employee_count || selectedCompany.annual_revenue) && (
                <div className="mb-8">
                  <div className="bg-blue-500 text-white px-4 py-2 rounded-t-md">
                    <h4 className="font-semibold">📈 Chiffres clés et activité</h4>
                  </div>
                  <div className="border border-blue-500 border-t-0 rounded-b-md p-4 bg-blue-50">
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6 text-sm">
                      {selectedCompany.employee_count && (
                        <div>
                          <p><span className="font-medium">Effectif site:</span> 
                            <span className="ml-2">{selectedCompany.employee_count.toLocaleString()}</span>
                          </p>
                        </div>
                      )}
                      {selectedCompany.industry && (
                        <div>
                          <p><span className="font-medium">Siège/établissement:</span> 
                            <span className="ml-2">Siège</span>
                          </p>
                        </div>
                      )}
                      {selectedCompany.industry && (
                        <div className="md:col-span-2">
                          <p><span className="font-medium">Secteur d'activité:</span> 
                            <span className="ml-2">{selectedCompany.industry}</span>
                          </p>
                        </div>
                      )}
                      {selectedCompany.annual_revenue && (
                        <div className="md:col-span-2">
                          <p><span className="font-medium">Chiffre d'affaires:</span> 
                            <span className="ml-2">{formatCurrency(selectedCompany.annual_revenue)}</span>
                          </p>
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              )}
              
              {/* Informations complémentaires */}
              {selectedCompany.website && (
                <div className="mb-6">
                  <p className="text-sm">
                    <span className="font-medium">Site web:</span>
                    <a href={selectedCompany.website} target="_blank" rel="noopener noreferrer" 
                       className="text-blue-600 hover:text-blue-800 ml-2 underline">
                      {selectedCompany.website}
                    </a>
                  </p>
                </div>
              )}
              
              <div className="mt-6 pt-6 border-t border-gray-200">
                <div className="flex justify-between items-center text-xs text-gray-500">
                  <p>Dernière mise à jour: {new Date(selectedCompany.last_updated).toLocaleString('fr-FR')}</p>
                  <p>Source: {selectedCompany.data_source || "D&B API"}</p>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Cached Companies */}
        {activeTab === "cached" && (
          <div className="bg-white rounded-lg shadow">
            <div className="px-6 py-4 border-b border-gray-200">
              <h3 className="text-lg font-medium text-gray-900">
                Entreprises consultées récemment
              </h3>
            </div>
            {cachedCompanies.length === 0 ? (
              <div className="px-6 py-8 text-center text-gray-500">
                Aucune entreprise consultée récemment
              </div>
            ) : (
              <div className="divide-y divide-gray-200">
                {cachedCompanies.map((company, index) => (
                  <div key={index} className="px-6 py-4 hover:bg-gray-50 cursor-pointer"
                       onClick={() => handleSelectCompany(company)}>
                    <div className="flex justify-between items-start">
                      <div className="flex-1">
                        <h4 className="text-sm font-medium text-gray-900">
                          {company.company_name}
                        </h4>
                        <p className="text-sm text-gray-500 mt-1">
                          DUNS: {company.duns}
                        </p>
                        <p className="text-sm text-gray-500">
                          Consulté le: {new Date(company.last_updated).toLocaleDateString('fr-FR')}
                        </p>
                        {company.search_criteria && (
                          <p className="text-xs text-blue-600 mt-1">
                            Critères: {getSearchCriteriaText(company.search_criteria)}
                          </p>
                        )}
                      </div>
                      <button className="ml-4 px-3 py-1 bg-blue-100 text-blue-700 rounded-full text-xs hover:bg-blue-200 transition-colors">
                        Voir détails
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

export default App;