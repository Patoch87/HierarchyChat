from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, field_validator
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timedelta
import httpx
import base64
import json

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI(title="D&B Business Partner Search API", version="1.0.0")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Token cache for D&B API
token_cache = {"token": "", "expiry": datetime.now()}

# D&B API Base URL
DNB_API_BASE = "https://plus.dnb.com"

# Define Complete Models from D&B JSON Examples
class TransactionDetail(BaseModel):
    transactionID: Optional[str] = None
    transactionTimestamp: Optional[str] = None
    inLanguage: Optional[str] = None

class InquiryDetail(BaseModel):
    duns: Optional[str] = None
    blockIDs: Optional[List[str]] = None

class PrimaryIndustryCode(BaseModel):
    usSicV4: Optional[str] = None
    usSicV4Description: Optional[str] = None

class TelephoneInfo(BaseModel):
    telephoneNumber: Optional[str] = None
    isdCode: Optional[str] = None

class OperatingStatus(BaseModel):
    description: Optional[str] = None
    dnbCode: Optional[int] = None

class OperatingSubStatus(BaseModel):
    description: Optional[str] = None
    dnbCode: Optional[int] = None
    startDate: Optional[str] = None

class DetailedOperatingStatus(BaseModel):
    description: Optional[str] = None
    dnbCode: Optional[int] = None

class SubjectHandlingDetail(BaseModel):
    description: Optional[str] = None
    dnbCode: Optional[int] = None

class DunsControlStatus(BaseModel):
    operatingStatus: Optional[OperatingStatus] = None
    isMarketable: Optional[bool] = None
    isMailUndeliverable: Optional[bool] = None
    isTelephoneDisconnected: Optional[bool] = None
    isDelisted: Optional[bool] = None
    subjectHandlingDetails: Optional[List[SubjectHandlingDetail]] = None
    firstReportDate: Optional[str] = None
    operatingSubStatus: Optional[OperatingSubStatus] = None
    detailedOperatingStatus: Optional[DetailedOperatingStatus] = None

class TradeStyleName(BaseModel):
    name: Optional[str] = None
    priority: Optional[int] = None

class Language(BaseModel):
    description: Optional[str] = None
    dnbCode: Optional[int] = None

class WritingScript(BaseModel):
    pass  # Can be empty object

class AddressCountry(BaseModel):
    name: Optional[str] = None
    isoAlpha2Code: Optional[str] = None

class ContinentalRegion(BaseModel):
    name: Optional[str] = None

class AddressLocality(BaseModel):
    name: Optional[str] = None

class AddressRegion(BaseModel):
    name: Optional[str] = None
    abbreviatedName: Optional[str] = None
    isoSubDivisionName: Optional[str] = None
    isoSubDivisionCode: Optional[str] = None

class AddressCounty(BaseModel):
    name: Optional[str] = None

class PostalCodePosition(BaseModel):
    description: Optional[str] = None
    dnbCode: Optional[int] = None

class StreetAddress(BaseModel):
    line1: Optional[str] = None
    line2: Optional[str] = None

class PostOfficeBox(BaseModel):
    pass  # Can be empty

class StandardAddressCode(BaseModel):
    pass  # Array of objects

class PrimaryAddress(BaseModel):
    language: Optional[Language] = None
    addressCountry: Optional[AddressCountry] = None
    continentalRegion: Optional[ContinentalRegion] = None
    addressLocality: Optional[AddressLocality] = None
    minorTownName: Optional[str] = None
    addressRegion: Optional[AddressRegion] = None
    addressCounty: Optional[AddressCounty] = None
    postalCode: Optional[str] = None
    postalCodePosition: Optional[PostalCodePosition] = None
    streetNumber: Optional[str] = None
    streetName: Optional[str] = None
    streetAddress: Optional[StreetAddress] = None
    postOfficeBox: Optional[PostOfficeBox] = None
    standardAddressCodes: Optional[List[StandardAddressCode]] = None
    isRegisteredAddress: Optional[bool] = None

class MultilingualAddress(BaseModel):
    language: Optional[Language] = None
    writingScript: Optional[WritingScript] = None
    addressCountry: Optional[AddressCountry] = None
    continentalRegion: Optional[ContinentalRegion] = None
    addressLocality: Optional[AddressLocality] = None
    minorTownName: Optional[str] = None
    addressRegion: Optional[AddressRegion] = None
    addressCounty: Optional[AddressCounty] = None
    postalCode: Optional[str] = None
    streetNumber: Optional[str] = None
    streetName: Optional[str] = None
    streetAddress: Optional[StreetAddress] = None

class Activity(BaseModel):
    description: Optional[str] = None
    language: Optional[Language] = None

class RegistrationNumberClass(BaseModel):
    description: Optional[str] = None
    dnbCode: Optional[int] = None

class RegistrationNumber(BaseModel):
    registrationNumber: Optional[str] = None
    typeDescription: Optional[str] = None
    typeDnBCode: Optional[int] = None
    registrationNumberClass: Optional[RegistrationNumberClass] = None
    isPreferredRegistrationNumber: Optional[bool] = None
    registrationLocation: Optional[str] = None

class EmailAddress(BaseModel):
    address: Optional[str] = None

class UnspscCode(BaseModel):
    code: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[int] = None

class MultilingualName(BaseModel):
    language: Optional[Language] = None
    name: Optional[str] = None
    writingScript: Optional[WritingScript] = None

class WebsiteAddress(BaseModel):
    url: Optional[str] = None
    domainName: Optional[str] = None

class StockExchange(BaseModel):
    name: Optional[str] = None

class BlockStatus(BaseModel):
    blockID: Optional[str] = None
    status: Optional[str] = None
    reason: Optional[str] = None

class CompleteOrganization(BaseModel):
    duns: Optional[str] = None
    isNonClassifiedEstablishment: Optional[bool] = None
    primaryIndustryCode: Optional[PrimaryIndustryCode] = None
    primaryName: Optional[str] = None
    certifiedEmail: Optional[str] = None
    telephone: Optional[List[TelephoneInfo]] = None
    dunsControlStatus: Optional[DunsControlStatus] = None
    tradeStyleNames: Optional[List[TradeStyleName]] = None
    multiLingualSearchNames: Optional[List[Any]] = None
    multilingualPrimaryAddress: Optional[List[MultilingualAddress]] = None
    countryISOAlpha2Code: Optional[str] = None
    primaryAddress: Optional[PrimaryAddress] = None
    securitiesReportID: Optional[str] = None
    activities: Optional[List[Activity]] = None
    defaultCurrency: Optional[str] = None
    registrationNumbers: Optional[List[RegistrationNumber]] = None
    email: Optional[List[EmailAddress]] = None
    unspscCodes: Optional[List[UnspscCode]] = None
    multilingualPrimaryName: Optional[List[MultilingualName]] = None
    multilingualRegisteredNames: Optional[List[MultilingualName]] = None
    multilingualTradestyleNames: Optional[List[MultilingualName]] = None
    preferredLanguage: Optional[Language] = None
    legalEntityIdentifier: Optional[str] = None
    stockExchanges: Optional[List[StockExchange]] = None
    websiteAddress: Optional[List[WebsiteAddress]] = None
    standardizedStockExchanges: Optional[List[Any]] = None

class CompleteDnBResponse(BaseModel):
    transactionDetail: Optional[TransactionDetail] = None
    inquiryDetail: Optional[InquiryDetail] = None
    organization: Optional[CompleteOrganization] = None
    blockStatus: Optional[List[BlockStatus]] = None

class UnifiedSearchRequest(BaseModel):
    # Recherche par différents critères
    company_name: Optional[str] = None
    duns: Optional[str] = None
    
    # Address fields (enhanced)
    address: Optional[str] = None
    street_address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    postal_code: Optional[str] = None
    country: Optional[str] = None
    
    # Contact information
    national_id: Optional[str] = None
    phone: Optional[str] = None
    website: Optional[str] = None
    email: Optional[str] = None
    
    # Business characteristics
    industry: Optional[str] = None
    business_type: Optional[str] = None
    employee_count_min: Optional[int] = None
    employee_count_max: Optional[int] = None
    annual_revenue_min: Optional[str] = None
    annual_revenue_max: Optional[str] = None
    year_started_min: Optional[int] = None
    year_started_max: Optional[int] = None
    operating_status: Optional[str] = None
    
    # Legal and registration
    legal_name: Optional[str] = None
    trade_name: Optional[str] = None
    stock_exchange: Optional[str] = None
    
    @field_validator('duns')
    @classmethod
    def validate_duns(cls, v):
        if v:
            # Remove any spaces or dashes
            cleaned = v.replace(' ', '').replace('-', '')
            if not cleaned.isdigit():
                raise ValueError("DUNS number must contain only digits")
            if len(cleaned) != 9:
                raise ValueError("DUNS number must be exactly 9 digits")
            return cleaned
        return v

class DUNSRequest(BaseModel):
    duns: str
    
    @field_validator('duns')
    @classmethod
    def validate_duns(cls, v):
        # Remove any spaces or dashes
        cleaned = v.replace(' ', '').replace('-', '')
        if not cleaned.isdigit():
            raise ValueError("DUNS number must contain only digits")
        if len(cleaned) != 9:
            raise ValueError("DUNS number must be exactly 9 digits")
        return cleaned

class CompanySearchRequest(BaseModel):
    name: str
    country: Optional[str] = None

class ExtendedBusinessPartnerInfo(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    
    # Transaction et Inquiry Details
    transaction_detail: Optional[TransactionDetail] = None
    inquiry_detail: Optional[InquiryDetail] = None
    
    # Organization Complete - Tous les champs D&B
    duns: str
    is_non_classified_establishment: Optional[bool] = None
    primary_industry_code: Optional[PrimaryIndustryCode] = None
    primary_name: Optional[str] = None
    certified_email: Optional[str] = None
    telephone: Optional[List[TelephoneInfo]] = None
    duns_control_status: Optional[DunsControlStatus] = None
    trade_style_names: Optional[List[TradeStyleName]] = None
    multi_lingual_search_names: Optional[List[Any]] = None
    multilingual_primary_address: Optional[List[MultilingualAddress]] = None
    country_iso_alpha2_code: Optional[str] = None
    primary_address: Optional[PrimaryAddress] = None
    securities_report_id: Optional[str] = None
    activities: Optional[List[Activity]] = None
    default_currency: Optional[str] = None
    registration_numbers: Optional[List[RegistrationNumber]] = None
    email: Optional[List[EmailAddress]] = None
    unspsc_codes: Optional[List[UnspscCode]] = None
    multilingual_primary_name: Optional[List[MultilingualName]] = None
    multilingual_registered_names: Optional[List[MultilingualName]] = None
    multilingual_tradestyle_names: Optional[List[MultilingualName]] = None
    preferred_language: Optional[Language] = None
    legal_entity_identifier: Optional[str] = None
    stock_exchanges: Optional[List[StockExchange]] = None
    website_address: Optional[List[WebsiteAddress]] = None
    standardized_stock_exchanges: Optional[List[Any]] = None
    
    # Block Status
    block_status: Optional[List[BlockStatus]] = None
    
    # Ranking Info (pour compatibilité)
    match_grade: Optional[int] = None
    confidence_code: Optional[int] = None
    ranking_info: Optional[Dict[str, Any]] = None
    
    # Méta-données
    search_criteria: Optional[Dict[str, Any]] = None
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    data_source: Optional[str] = "D&B API Company Info L1"

class BusinessPartnerInfo(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    duns: str
    company_name: str
    legal_name: Optional[str] = None
    address: Optional[Dict[str, Any]] = None
    phone: Optional[str] = None
    website: Optional[str] = None
    industry: Optional[str] = None
    employee_count: Optional[int] = None
    annual_revenue: Optional[str] = None
    risk_rating: Optional[str] = None
    business_type: Optional[str] = None
    year_started: Optional[int] = None
    status: Optional[str] = None
    search_criteria: Optional[Dict[str, Any]] = None
    last_updated: datetime = Field(default_factory=datetime.utcnow)

class SearchResult(BaseModel):
    results: List[Dict[str, Any]]
    total_count: int
    search_query: str
    search_criteria: Dict[str, Any]

# D&B API Integration Functions
async def get_duns_token():
    """Get access token from D&B API"""
    try:
        consumer_key = os.getenv('DUNS_CONSUMER_KEY')
        consumer_secret = os.getenv('DUNS_CONSUMER_SECRET')
        
        if not consumer_key or not consumer_secret:
            raise HTTPException(status_code=500, detail="D&B API credentials not configured")
            
        auth_string = f"{consumer_key}:{consumer_secret}"
        encoded_credentials = base64.b64encode(auth_string.encode()).decode()
        
        headers = {
            "Authorization": f"Basic {encoded_credentials}",
            "Content-Type": "application/x-www-form-urlencoded"
        }
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{DNB_API_BASE}/v3/token",
                headers=headers,
                data="grant_type=client_credentials"
            )
            
            if response.status_code != 200:
                logger.error(f"D&B authentication failed: {response.status_code} - {response.text}")
                raise HTTPException(status_code=401, detail="D&B authentication failed")
                
            token_data = response.json()
            return token_data["access_token"]
            
    except httpx.RequestError as e:
        logger.error(f"D&B API connection error: {str(e)}")
        raise HTTPException(status_code=503, detail="Unable to connect to D&B API")
    except Exception as e:
        logger.error(f"Error getting D&B token: {str(e)}")
        raise HTTPException(status_code=500, detail="Authentication error")

async def get_cached_token():
    """Get cached token or refresh if expired"""
    if datetime.now() > token_cache["expiry"]:
        token_cache["token"] = await get_duns_token()
        token_cache["expiry"] = datetime.now() + timedelta(hours=1)
    return token_cache["token"]

def parse_complete_dnb_data(data: Dict[str, Any], duns: str, search_criteria: Dict[str, Any] = None) -> ExtendedBusinessPartnerInfo:
    """Parse complete D&B API response with ALL attributes from JSON example"""
    try:
        logger.info(f"=== PARSING COMPLETE D&B DATA ===")
        logger.info(f"Full D&B response data: {json.dumps(data, indent=2, default=str)}")
        
        # Extraire tous les niveaux de la réponse D&B
        transaction_detail = None
        inquiry_detail = None
        organization = None
        block_status = None
        
        if "transactionDetail" in data:
            tx_detail = data["transactionDetail"]
            transaction_detail = TransactionDetail(
                transactionID=tx_detail.get("transactionID"),
                transactionTimestamp=tx_detail.get("transactionTimestamp"),
                inLanguage=tx_detail.get("inLanguage")
            )
        
        if "inquiryDetail" in data:
            inq_detail = data["inquiryDetail"]
            inquiry_detail = InquiryDetail(
                duns=inq_detail.get("duns"),
                blockIDs=inq_detail.get("blockIDs")
            )
        
        if "blockStatus" in data:
            block_status = [BlockStatus(**block) for block in data["blockStatus"]]
        
        # Extraire organization complète
        if "organization" in data:
            org_data = data["organization"]
            
            # Primary Industry Code
            primary_industry = None
            if org_data.get("primaryIndustryCode"):
                pic = org_data["primaryIndustryCode"]
                primary_industry = PrimaryIndustryCode(
                    usSicV4=pic.get("usSicV4"),
                    usSicV4Description=pic.get("usSicV4Description")
                )
            
            # Telephone
            telephone_list = []
            for tel in org_data.get("telephone", []):
                telephone_list.append(TelephoneInfo(
                    telephoneNumber=tel.get("telephoneNumber"),
                    isdCode=tel.get("isdCode")
                ))
            
            # DUNS Control Status
            duns_control = None
            if org_data.get("dunsControlStatus"):
                dcs = org_data["dunsControlStatus"]
                
                operating_status = None
                if dcs.get("operatingStatus"):
                    os_data = dcs["operatingStatus"]
                    operating_status = OperatingStatus(
                        description=os_data.get("description"),
                        dnbCode=os_data.get("dnbCode")
                    )
                
                operating_sub_status = None
                if dcs.get("operatingSubStatus"):
                    oss_data = dcs["operatingSubStatus"]
                    operating_sub_status = OperatingSubStatus(
                        description=oss_data.get("description"),
                        dnbCode=oss_data.get("dnbCode"),
                        startDate=oss_data.get("startDate")
                    )
                
                detailed_operating_status = None
                if dcs.get("detailedOperatingStatus"):
                    dos_data = dcs["detailedOperatingStatus"]
                    detailed_operating_status = DetailedOperatingStatus(
                        description=dos_data.get("description"),
                        dnbCode=dos_data.get("dnbCode")
                    )
                
                duns_control = DunsControlStatus(
                    operatingStatus=operating_status,
                    isMarketable=dcs.get("isMarketable"),
                    isMailUndeliverable=dcs.get("isMailUndeliverable"),
                    isTelephoneDisconnected=dcs.get("isTelephoneDisconnected"),
                    isDelisted=dcs.get("isDelisted"),
                    subjectHandlingDetails=[SubjectHandlingDetail(
                        description=detail.get("description"),
                        dnbCode=detail.get("dnbCode")
                    ) for detail in dcs.get("subjectHandlingDetails", [])],
                    firstReportDate=dcs.get("firstReportDate"),
                    operatingSubStatus=operating_sub_status,
                    detailedOperatingStatus=detailed_operating_status
                )
            
            # Trade Style Names
            trade_styles = []
            for ts in org_data.get("tradeStyleNames", []):
                trade_styles.append(TradeStyleName(
                    name=ts.get("name"),
                    priority=ts.get("priority")
                ))
            
            # Primary Address
            primary_addr = None
            if org_data.get("primaryAddress"):
                pa = org_data["primaryAddress"]
                
                language = None
                if pa.get("language"):
                    lang = pa["language"]
                    language = Language(
                        description=lang.get("description"),
                        dnbCode=lang.get("dnbCode")
                    )
                
                address_country = None
                if pa.get("addressCountry"):
                    ac = pa["addressCountry"]
                    address_country = AddressCountry(
                        name=ac.get("name"),
                        isoAlpha2Code=ac.get("isoAlpha2Code")
                    )
                
                continental_region = None
                if pa.get("continentalRegion"):
                    cr = pa["continentalRegion"]
                    continental_region = ContinentalRegion(name=cr.get("name"))
                
                address_locality = None
                if pa.get("addressLocality"):
                    al = pa["addressLocality"]
                    address_locality = AddressLocality(name=al.get("name"))
                
                address_region = None
                if pa.get("addressRegion"):
                    ar = pa["addressRegion"]
                    address_region = AddressRegion(
                        name=ar.get("name"),
                        abbreviatedName=ar.get("abbreviatedName"),
                        isoSubDivisionName=ar.get("isoSubDivisionName"),
                        isoSubDivisionCode=ar.get("isoSubDivisionCode")
                    )
                
                address_county = None
                if pa.get("addressCounty"):
                    aco = pa["addressCounty"]
                    address_county = AddressCounty(name=aco.get("name"))
                
                postal_code_position = None
                if pa.get("postalCodePosition"):
                    pcp = pa["postalCodePosition"]
                    postal_code_position = PostalCodePosition(
                        description=pcp.get("description"),
                        dnbCode=pcp.get("dnbCode")
                    )
                
                street_address = None
                if pa.get("streetAddress"):
                    sa = pa["streetAddress"]
                    street_address = StreetAddress(
                        line1=sa.get("line1"),
                        line2=sa.get("line2")
                    )
                
                primary_addr = PrimaryAddress(
                    language=language,
                    addressCountry=address_country,
                    continentalRegion=continental_region,
                    addressLocality=address_locality,
                    minorTownName=pa.get("minorTownName"),
                    addressRegion=address_region,
                    addressCounty=address_county,
                    postalCode=pa.get("postalCode"),
                    postalCodePosition=postal_code_position,
                    streetNumber=pa.get("streetNumber"),
                    streetName=pa.get("streetName"),
                    streetAddress=street_address,
                    postOfficeBox=PostOfficeBox(),
                    standardAddressCodes=[],
                    isRegisteredAddress=pa.get("isRegisteredAddress")
                )
            
            # Activities
            activities_list = []
            for act in org_data.get("activities", []):
                lang = None
                if act.get("language"):
                    l = act["language"]
                    lang = Language(description=l.get("description"), dnbCode=l.get("dnbCode"))
                activities_list.append(Activity(
                    description=act.get("description"),
                    language=lang
                ))
            
            # Registration Numbers
            reg_numbers = []
            for rn in org_data.get("registrationNumbers", []):
                reg_class = None
                if rn.get("registrationNumberClass"):
                    rnc = rn["registrationNumberClass"]
                    reg_class = RegistrationNumberClass(
                        description=rnc.get("description"),
                        dnbCode=rnc.get("dnbCode")
                    )
                
                reg_numbers.append(RegistrationNumber(
                    registrationNumber=rn.get("registrationNumber"),
                    typeDescription=rn.get("typeDescription"),
                    typeDnBCode=rn.get("typeDnBCode"),
                    registrationNumberClass=reg_class,
                    isPreferredRegistrationNumber=rn.get("isPreferredRegistrationNumber"),
                    registrationLocation=rn.get("registrationLocation")
                ))
            
            # Email
            email_list = []
            for email in org_data.get("email", []):
                email_list.append(EmailAddress(address=email.get("address")))
            
            # UNSPSC Codes
            unspsc_list = []
            for code in org_data.get("unspscCodes", []):
                unspsc_list.append(UnspscCode(
                    code=code.get("code"),
                    description=code.get("description"),
                    priority=code.get("priority")
                ))
            
            # Multilingual Names
            ml_primary = []
            for name in org_data.get("multilingualPrimaryName", []):
                lang = None
                if name.get("language"):
                    l = name["language"]
                    lang = Language(description=l.get("description"), dnbCode=l.get("dnbCode"))
                ml_primary.append(MultilingualName(
                    language=lang,
                    name=name.get("name"),
                    writingScript=WritingScript()
                ))
            
            # Preferred Language
            pref_lang = None
            if org_data.get("preferredLanguage"):
                pl = org_data["preferredLanguage"]
                pref_lang = Language(
                    description=pl.get("description"),
                    dnbCode=pl.get("dnbCode")
                )
            
            # Stock Exchanges
            stock_ex = []
            for se in org_data.get("stockExchanges", []):
                stock_ex.append(StockExchange(name=se.get("name")))
            
            # Website Address
            websites = []
            for wa in org_data.get("websiteAddress", []):
                websites.append(WebsiteAddress(
                    url=wa.get("url"),
                    domainName=wa.get("domainName")
                ))
            
            # Multilingual Addresses
            ml_addresses = []
            for addr in org_data.get("multilingualPrimaryAddress", []):
                lang = None
                if addr.get("language"):
                    l = addr["language"]
                    lang = Language(description=l.get("description"), dnbCode=l.get("dnbCode"))
                
                addr_country = None
                if addr.get("addressCountry"):
                    ac = addr["addressCountry"]
                    addr_country = AddressCountry(
                        name=ac.get("name"),
                        isoAlpha2Code=ac.get("isoAlpha2Code")
                    )
                
                cont_region = None
                if addr.get("continentalRegion"):
                    cr = addr["continentalRegion"]
                    cont_region = ContinentalRegion(name=cr.get("name"))
                
                addr_locality = None
                if addr.get("addressLocality"):
                    al = addr["addressLocality"]
                    addr_locality = AddressLocality(name=al.get("name"))
                
                addr_region = None
                if addr.get("addressRegion"):
                    ar = addr["addressRegion"]
                    addr_region = AddressRegion(name=ar.get("name"))
                
                addr_county = None
                if addr.get("addressCounty"):
                    aco = addr["addressCounty"]
                    addr_county = AddressCounty(name=aco.get("name"))
                
                street_addr = None
                if addr.get("streetAddress"):
                    sa = addr["streetAddress"]
                    street_addr = StreetAddress(
                        line1=sa.get("line1"),
                        line2=sa.get("line2")
                    )
                
                ml_addresses.append(MultilingualAddress(
                    language=lang,
                    writingScript=WritingScript(),
                    addressCountry=addr_country,
                    continentalRegion=cont_region,
                    addressLocality=addr_locality,
                    minorTownName=addr.get("minorTownName"),
                    addressRegion=addr_region,
                    addressCounty=addr_county,
                    postalCode=addr.get("postalCode"),
                    streetNumber=addr.get("streetNumber"),
                    streetName=addr.get("streetName"),
                    streetAddress=street_addr
                ))
        
        logger.info(f"Successfully parsed complete D&B data for: {org_data.get('primaryName', 'Unknown')}")
        
        return ExtendedBusinessPartnerInfo(
            # Transaction Details
            transaction_detail=transaction_detail,
            inquiry_detail=inquiry_detail,
            
            # Organization Complete
            duns=duns,
            is_non_classified_establishment=org_data.get("isNonClassifiedEstablishment"),
            primary_industry_code=primary_industry,
            primary_name=org_data.get("primaryName"),
            certified_email=org_data.get("certifiedEmail"),
            telephone=telephone_list if telephone_list else None,
            duns_control_status=duns_control,
            trade_style_names=trade_styles if trade_styles else None,
            multi_lingual_search_names=org_data.get("multiLingualSearchNames"),
            multilingual_primary_address=ml_addresses if ml_addresses else None,
            country_iso_alpha2_code=org_data.get("countryISOAlpha2Code"),
            primary_address=primary_addr,
            securities_report_id=org_data.get("securitiesReportID"),
            activities=activities_list if activities_list else None,
            default_currency=org_data.get("defaultCurrency"),
            registration_numbers=reg_numbers if reg_numbers else None,
            email=email_list if email_list else None,
            unspsc_codes=unspsc_list if unspsc_list else None,
            multilingual_primary_name=ml_primary if ml_primary else None,
            multilingual_registered_names=[],
            multilingual_tradestyle_names=[],
            preferred_language=pref_lang,
            legal_entity_identifier=org_data.get("legalEntityIdentifier"),
            stock_exchanges=stock_ex if stock_ex else None,
            website_address=websites if websites else None,
            standardized_stock_exchanges=org_data.get("standardizedStockExchanges"),
            
            # Block Status
            block_status=block_status,
            
            # Search metadata
            search_criteria=search_criteria,
            data_source="D&B API Company Info L1 (Complete)"
        )
        
    except Exception as e:
        logger.error(f"Error parsing complete D&B data: {str(e)}")
        return ExtendedBusinessPartnerInfo(
            duns=duns,
            primary_name="Error parsing data",
            search_criteria=search_criteria
        )

async def try_dnb_match_and_clean(search_request: UnifiedSearchRequest) -> Optional[List[Dict[str, Any]]]:
    """Utilise l'API D&B Match and Clean avec ranking intelligent"""
    try:
        token = await get_cached_token()
        headers = {"Authorization": f"Bearer {token}"}
        
        logger.info(f"Using D&B Match and Clean API for search")
        
        # Construire la requête selon les critères D&B
        match_request = {}
        
        # 1. DUNS a la priorité absolue
        if search_request.duns:
            match_request["duns"] = search_request.duns
            logger.info(f"Match request: DUNS lookup for {search_request.duns}")
        else:
            # 2. Recherche par nom et adresse
            if search_request.company_name:
                match_request["organizationName"] = search_request.company_name
                
            # Ajouter les détails d'adresse pour améliorer la précision
            if search_request.address:
                match_request["streetAddressLine"] = search_request.address
            
            if search_request.city:
                match_request["primaryTownName"] = search_request.city
                
            if search_request.country:
                # Convertir le nom du pays en code ISO si nécessaire
                country_codes = {
                    "United States": "US", "France": "FR", "Germany": "DE", 
                    "United Kingdom": "GB", "Canada": "CA", "Sweden": "SE",
                    "Spain": "ES", "Italy": "IT", "Netherlands": "NL"
                }
                country_code = country_codes.get(search_request.country, search_request.country)
                match_request["countryISOAlpha2Code"] = country_code
            else:
                # Par défaut, rechercher aux États-Unis si pas de pays spécifié
                match_request["countryISOAlpha2Code"] = "US"
            
            # 3. Recherche par téléphone si disponible
            if search_request.phone and not search_request.company_name:
                match_request["telephoneNumber"] = search_request.phone
            
            # 4. NOUVEAU: Recherche par identifiant national (SIRET, etc.)
            if search_request.national_id:
                # Essayer différents formats selon le pays
                if search_request.country == "France" or match_request.get("countryISOAlpha2Code") == "FR":
                    # Pour la France, essayer SIRET et SIREN
                    if len(search_request.national_id) == 14:  # SIRET
                        match_request["nationalRegistrationNumber"] = search_request.national_id
                        logger.info(f"Match request: French SIRET lookup for {search_request.national_id}")
                    elif len(search_request.national_id) == 9:  # SIREN
                        match_request["nationalRegistrationNumber"] = search_request.national_id
                        logger.info(f"Match request: French SIREN lookup for {search_request.national_id}")
                else:
                    # Pour autres pays, utiliser l'identifiant tel quel
                    match_request["nationalRegistrationNumber"] = search_request.national_id
                    logger.info(f"Match request: National ID lookup for {search_request.national_id}")
                
            logger.info(f"Match request: Name/Address lookup with params: {match_request}")
        
        # Ajouter les critères d'exclusion pour des résultats de qualité
        match_request["exclusionCriteria"] = [
            "ExcludeOutofBusiness",
            "ExcludeUndeliverable", 
            "ExcludeUnreachable"
        ]
        
        # Définir la confiance minimale (4-10, où 10 = correspondance parfaite)
        match_request["candidatePerEntityMaximumQuantity"] = 10
        match_request["matchGradeMinimum"] = 4  # Accepter les correspondances de confiance 4+
        
        # Faire l'appel à l'API D&B Match and Clean
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{DNB_API_BASE}/v1/match/cleanse",
                headers=headers,
                json=match_request
            )
            
            if response.status_code == 200:
                data = response.json()
                logger.info(f"SUCCESS: D&B Match and Clean returned {response.status_code}")
                
                # Parser les résultats avec ranking
                candidates = data.get("matchCandidates", [])
                
                ranked_results = []
                for candidate in candidates:
                    try:
                        # Extraire les informations de ranking
                        match_grade = candidate.get("matchGrade", 0)
                        confidence_code = candidate.get("confidenceCode", 0)
                        
                        # Organisation data
                        org = candidate.get("organization", {})
                        duns = org.get("duns", "")
                        
                        # Créer le résultat avec ranking
                        result = {
                            "duns": duns,
                            "company_name": org.get("primaryName", ""),
                            "legal_name": org.get("legalName", ""),
                            "address": {
                                "street": org.get("primaryAddress", {}).get("streetAddress", {}).get("line1", ""),
                                "city": org.get("primaryAddress", {}).get("addressLocality", {}).get("name", ""),
                                "state": org.get("primaryAddress", {}).get("addressRegion", {}).get("name", ""),
                                "postal_code": org.get("primaryAddress", {}).get("postalCode", ""),
                                "country": org.get("primaryAddress", {}).get("addressCountry", {}).get("name", "")
                            },
                            "phone": org.get("telephone", [{}])[0].get("telephoneNumber", "") if org.get("telephone") else "",
                            "industry": org.get("primaryIndustryCode", {}).get("usSicV4Description", ""),
                            
                            # Informations de ranking D&B
                            "match_grade": match_grade,
                            "confidence_code": confidence_code,
                            "ranking_info": {
                                "match_grade": match_grade,
                                "confidence_code": confidence_code,
                                "confidence_description": get_confidence_description(confidence_code),
                                "match_quality": get_match_quality(match_grade),
                                "is_high_confidence": confidence_code >= 8,
                                "is_recommended": confidence_code >= 6
                            },
                            
                            "search_criteria": {k: v for k, v in {
                                "company_name": search_request.company_name,
                                "duns": search_request.duns,
                                "city": search_request.city,
                                "country": search_request.country,
                                "address": search_request.address,
                                "national_id": search_request.national_id,
                                "phone": search_request.phone
                            }.items() if v and v.strip()},
                            
                            "data_source": "D&B Match and Clean API"
                        }
                        
                        ranked_results.append(result)
                        
                    except Exception as e:
                        logger.warning(f"Error parsing candidate: {str(e)}")
                        continue
                
                # Trier par ranking (confidence_code décroissant, puis match_grade décroissant)
                ranked_results.sort(key=lambda x: (x["confidence_code"], x["match_grade"]), reverse=True)
                
                logger.info(f"Successfully parsed {len(ranked_results)} ranked candidates from D&B Match and Clean")
                return ranked_results
                
            elif response.status_code == 404:
                logger.info("D&B Match and Clean: No matches found")
                return []
            else:
                logger.warning(f"D&B Match and Clean failed: {response.status_code} - {response.text}")
                return None
                
    except Exception as e:
        logger.error(f"Error in D&B Match and Clean: {str(e)}")
        return None

async def search_by_registration_number(national_id: str, country: str = None) -> Optional[List[Dict[str, Any]]]:
    """Recherche dans les données cached par numéro d'enregistrement"""
    try:
        logger.info(f"Searching in cached data for registration number: {national_id}")
        
        # Rechercher dans la base de données cached
        query = {
            "$or": [
                {"registration_numbers.registrationNumber": {"$regex": national_id, "$options": "i"}},
                {"registration_numbers.registrationNumber": national_id},
            ]
        }
        
        if country:
            # Ajouter un filtre par pays si spécifié
            country_filter = {
                "$or": [
                    {"primary_address.addressCountry.name": {"$regex": country, "$options": "i"}},
                    {"country_iso_alpha2_code": {"$regex": country, "$options": "i"}}
                ]
            }
            query = {"$and": [query, country_filter]}
        
        # Rechercher dans les données étendues cached
        cached_results = await db.extended_business_partners.find(query).to_list(10)
        
        if cached_results:
            logger.info(f"Found {len(cached_results)} cached results for registration number")
            results = []
            
            for cached in cached_results:
                # Convertir en format de réponse standard
                result = {
                    "duns": cached.get("duns", ""),
                    "company_name": cached.get("primary_name", ""),
                    "legal_name": cached.get("primary_name", ""),  # Utiliser primary_name comme fallback
                    "address": {
                        "street": cached.get("primary_address", {}).get("streetAddress", {}).get("line1", "") if cached.get("primary_address") else "",
                        "city": cached.get("primary_address", {}).get("addressLocality", {}).get("name", "") if cached.get("primary_address") else "",
                        "state": cached.get("primary_address", {}).get("addressRegion", {}).get("name", "") if cached.get("primary_address") else "",
                        "postal_code": cached.get("primary_address", {}).get("postalCode", "") if cached.get("primary_address") else "",
                        "country": cached.get("primary_address", {}).get("addressCountry", {}).get("name", "") if cached.get("primary_address") else ""
                    },
                    "phone": cached.get("telephone", [{}])[0].get("telephoneNumber", "") if cached.get("telephone") else "",
                    "industry": cached.get("primary_industry_code", {}).get("usSicV4Description", "") if cached.get("primary_industry_code") else "",
                    "registration_numbers": cached.get("registration_numbers", []),
                    
                    # Ranking élevé pour correspondance par numéro d'enregistrement
                    "match_grade": 95,
                    "confidence_code": 9,
                    "ranking_info": {
                        "match_grade": 95,
                        "confidence_code": 9,
                        "confidence_description": "Correspondance par numéro d'enregistrement",
                        "match_quality": "Excellente",
                        "is_high_confidence": True,
                        "is_recommended": True
                    },
                    
                    "data_source": "Cache D&B (Recherche par numéro d'enregistrement)"
                }
                results.append(result)
            
            return results
        
        return None
        
    except Exception as e:
        logger.error(f"Error searching by registration number: {str(e)}")
        return None

def get_confidence_description(confidence_code: int) -> str:
    """Retourne la description du niveau de confiance D&B"""
    if confidence_code >= 9:
        return "Correspondance exacte"
    elif confidence_code >= 8:
        return "Correspondance très forte"
    elif confidence_code >= 6:
        return "Correspondance forte"
    elif confidence_code >= 4:
        return "Correspondance modérée"
    else:
        return "Correspondance faible"

def get_match_quality(match_grade: int) -> str:
    """Retourne la qualité de correspondance"""
    if match_grade >= 90:
        return "Excellente"
    elif match_grade >= 80:
        return "Très bonne"
    elif match_grade >= 70:
        return "Bonne"
    elif match_grade >= 60:
        return "Acceptable"
    else:
        return "Limitée"

def create_mock_company_data(search_request: UnifiedSearchRequest) -> List[BusinessPartnerInfo]:
    """Create mock company data for demonstration purposes"""
    mock_companies = [
        {
            "duns": "804735132",
            "company_name": "Apple Inc.",
            "legal_name": "Apple Inc.",
            "address": {
                "street": "One Apple Park Way",
                "city": "Cupertino",
                "state": "California",
                "postal_code": "95014",
                "country": "United States"
            },
            "phone": "+1-408-996-1010",
            "website": "https://www.apple.com",
            "email": "info@apple.com",
            "industry": "Computer Hardware Manufacturing",
            "business_type": "Corporation",
            "employee_count": 164000,
            "annual_revenue": "$394,328,000,000",
            "risk_rating": "1",
            "year_started": 1976,
            "status": "Active",
            "operating_status": "Active",
            "trade_names": ["Apple", "iPhone", "iPad", "Mac"],
            "stock_exchange": "NASDAQ"
        },
        {
            "duns": "006073700",
            "company_name": "Microsoft Corporation",
            "legal_name": "Microsoft Corporation",
            "address": {
                "street": "One Microsoft Way",
                "city": "Redmond",
                "state": "Washington",
                "postal_code": "98052",
                "country": "United States"
            },
            "phone": "+1-425-882-8080",
            "website": "https://www.microsoft.com",
            "email": "info@microsoft.com",
            "industry": "Software Publishers",
            "business_type": "Corporation",
            "employee_count": 221000,
            "annual_revenue": "$211,915,000,000",
            "risk_rating": "1",
            "year_started": 1975,
            "status": "Active",
            "operating_status": "Active",
            "trade_names": ["Microsoft", "Windows", "Office", "Azure"],
            "stock_exchange": "NASDAQ"
        },
        {
            "duns": "001570312",
            "company_name": "Google LLC",
            "legal_name": "Google LLC",
            "address": {
                "street": "1600 Amphitheatre Parkway",
                "city": "Mountain View",
                "state": "California",
                "postal_code": "94043",
                "country": "United States"
            },
            "phone": "+1-650-253-0000",
            "website": "https://www.google.com",
            "email": "info@google.com",
            "industry": "Internet Publishing and Broadcasting",
            "business_type": "Limited Liability Company",
            "employee_count": 156000,
            "annual_revenue": "$307,394,000,000",
            "risk_rating": "1",
            "year_started": 1998,
            "status": "Active",
            "operating_status": "Active",
            "trade_names": ["Google", "YouTube", "Chrome", "Android"],
            "stock_exchange": "NASDAQ"
        },
        {
            "duns": "281508188",
            "company_name": "Duns AB",
            "legal_name": "Duns AB",
            "address": {
                "street": "Follingbo Hallfrede 704",
                "city": "Visby",
                "state": "Gotland County",
                "postal_code": "621 91",
                "country": "Sweden"
            },
            "phone": "+46-90-7863990",
            "website": "https://www.duns.se",
            "email": "info@duns.se",
            "industry": "Computer Programming and Consultancy",
            "business_type": "Private Limited Company",
            "employee_count": 25,
            "annual_revenue": "$2,500,000",
            "risk_rating": "2",
            "year_started": 1995,
            "status": "Active",
            "operating_status": "Active",
            "trade_names": ["Duns"],
            "stock_exchange": "N/A"
        },
        {
            "duns": "123456789",
            "company_name": "Google France SARL",
            "legal_name": "Google France SARL",
            "address": {
                "street": "8 Rue de Londres",
                "city": "Paris",
                "state": "Île-de-France",
                "postal_code": "75009",
                "country": "France"
            },
            "phone": "+33-1-42-68-53-00",
            "website": "https://www.google.fr",
            "email": "info@google.fr",
            "industry": "Internet Publishing and Broadcasting",
            "business_type": "SARL",
            "employee_count": 800,
            "annual_revenue": "€2,500,000,000",
            "risk_rating": "1",
            "year_started": 2000,
            "status": "Active",
            "operating_status": "Active",
            "trade_names": ["Google France"],
            "stock_exchange": "N/A",
            # Registration numbers for France
            "registration_numbers": [
                {"number": "42472840000021", "type": "SIRET", "class": "Établissement", "is_preferred": True, "location": "Paris"},
                {"number": "424728400", "type": "SIREN", "class": "Entreprise", "is_preferred": False, "location": "Paris"},
                {"number": "FR19424728400", "type": "TVA Intracommunautaire", "class": "Fiscal", "is_preferred": False, "location": "France"}
            ]
        },
        {
            "duns": "987654321",
            "company_name": "Tesla Inc.",
            "legal_name": "Tesla Inc.",
            "address": {
                "street": "1 Tesla Road",
                "city": "Austin",
                "state": "Texas",
                "postal_code": "78725",
                "country": "United States"
            },
            "phone": "+1-512-516-8177",
            "website": "https://www.tesla.com",
            "email": "info@tesla.com",
            "industry": "Motor Vehicle Manufacturing",
            "business_type": "Corporation",
            "employee_count": 127855,
            "annual_revenue": "$96,773,000,000",
            "risk_rating": "2",
            "year_started": 2003,
            "status": "Active",
            "operating_status": "Active",
            "trade_names": ["Tesla", "Model S", "Model 3", "Model X", "Model Y"],
            "stock_exchange": "NASDAQ"
        },
        {
            "duns": "555666777",
            "company_name": "Amazon.com Inc.",
            "legal_name": "Amazon.com Inc.",
            "address": {
                "street": "410 Terry Avenue North",
                "city": "Seattle",
                "state": "Washington",
                "postal_code": "98109",
                "country": "United States"
            },
            "phone": "+1-206-266-1000",
            "website": "https://www.amazon.com",
            "email": "info@amazon.com",
            "industry": "Electronic Shopping and Mail-Order Houses",
            "business_type": "Corporation",
            "employee_count": 1541000,
            "annual_revenue": "$574,785,000,000",
            "risk_rating": "1",
            "year_started": 1994,
            "status": "Active",
            "operating_status": "Active",
            "trade_names": ["Amazon", "AWS", "Prime", "Alexa"],
            "stock_exchange": "NASDAQ"
        }
    ]
    
    # Enhanced filtering based on search criteria
    filtered_companies = []
    for company in mock_companies:
        match = True
        
        # Existing filters
        if search_request.company_name:
            if search_request.company_name.lower() not in company["company_name"].lower():
                match = False
                
        if search_request.duns:
            if search_request.duns != company["duns"]:
                match = False
                
        if search_request.city:
            if search_request.city.lower() not in company["address"]["city"].lower():
                match = False
                
        if search_request.country:
            if search_request.country.lower() not in company["address"]["country"].lower():
                match = False
        
        # New address filters
        if search_request.street_address:
            if search_request.street_address.lower() not in company["address"]["street"].lower():
                match = False
                
        if search_request.state:
            if search_request.state.lower() not in company["address"]["state"].lower():
                match = False
                
        if search_request.postal_code:
            if search_request.postal_code not in company["address"]["postal_code"]:
                match = False
        
        # Contact filters
        if search_request.phone:
            if search_request.phone not in company["phone"]:
                match = False
                
        if search_request.website:
            if search_request.website.lower() not in company["website"].lower():
                match = False
                
        if search_request.email:
            if search_request.email.lower() not in company["email"].lower():
                match = False
        
        # Business characteristic filters
        if search_request.industry:
            if search_request.industry.lower() not in company["industry"].lower():
                match = False
                
        if search_request.business_type:
            if search_request.business_type.lower() not in company["business_type"].lower():
                match = False
                
        if search_request.operating_status:
            if search_request.operating_status.lower() not in company["operating_status"].lower():
                match = False
                
        # Employee count range
        if search_request.employee_count_min:
            if company["employee_count"] < search_request.employee_count_min:
                match = False
                
        if search_request.employee_count_max:
            if company["employee_count"] > search_request.employee_count_max:
                match = False
                
        # Year started range
        if search_request.year_started_min:
            if company["year_started"] < search_request.year_started_min:
                match = False
                
        if search_request.year_started_max:
            if company["year_started"] > search_request.year_started_max:
                match = False
                
        # Legal name filter
        if search_request.legal_name:
            if search_request.legal_name.lower() not in company["legal_name"].lower():
                match = False
                
        # Trade name filter
        if search_request.trade_name:
            trade_match = False
            for trade_name in company.get("trade_names", []):
                if search_request.trade_name.lower() in trade_name.lower():
                    trade_match = True
                    break
            if not trade_match:
                match = False
                
        # Stock exchange filter
        if search_request.stock_exchange:
            if search_request.stock_exchange.lower() not in company["stock_exchange"].lower():
                match = False
        
        # Registration number search
        if search_request.national_id:
            reg_match = False
            if "registration_numbers" in company:
                for reg in company["registration_numbers"]:
                    if search_request.national_id in reg["number"]:
                        reg_match = True
                        break
            if not reg_match:
                match = False
                
        if match:
            # Add search criteria info
            company["search_criteria"] = {
                "company_name": search_request.company_name,
                "duns": search_request.duns,
                "address": search_request.address,
                "street_address": search_request.street_address,
                "city": search_request.city,
                "state": search_request.state,
                "postal_code": search_request.postal_code,
                "country": search_request.country,
                "national_id": search_request.national_id,
                "phone": search_request.phone,
                "website": search_request.website,
                "email": search_request.email,
                "industry": search_request.industry,
                "business_type": search_request.business_type,
                "employee_count_min": search_request.employee_count_min,
                "employee_count_max": search_request.employee_count_max,
                "year_started_min": search_request.year_started_min,
                "year_started_max": search_request.year_started_max,
                "operating_status": search_request.operating_status,
                "legal_name": search_request.legal_name,
                "trade_name": search_request.trade_name,
                "stock_exchange": search_request.stock_exchange
            }
            filtered_companies.append(BusinessPartnerInfo(**company))
    
    return filtered_companies

# API Endpoints
@api_router.get("/")
async def root():
    return {"message": "D&B Business Partner Search API", "version": "1.0.0"}

@api_router.post("/unified-search", response_model=SearchResult)
async def unified_search(request: UnifiedSearchRequest):
    """Recherche unifiée par différents critères"""
    try:
        # Vérifier qu'au moins un critère est fourni
        search_criteria = {
            "company_name": request.company_name,
            "duns": request.duns,
            "address": request.address,
            "street_address": request.street_address,
            "city": request.city,
            "state": request.state,
            "postal_code": request.postal_code,
            "country": request.country,
            "national_id": request.national_id,
            "phone": request.phone,
            "website": request.website,
            "email": request.email,
            "industry": request.industry,
            "business_type": request.business_type,
            "employee_count_min": request.employee_count_min,
            "employee_count_max": request.employee_count_max,
            "annual_revenue_min": request.annual_revenue_min,
            "annual_revenue_max": request.annual_revenue_max,
            "year_started_min": request.year_started_min,
            "year_started_max": request.year_started_max,
            "operating_status": request.operating_status,
            "legal_name": request.legal_name,
            "trade_name": request.trade_name,
            "stock_exchange": request.stock_exchange
        }
        
        # Filtrer les critères non vides
        active_criteria = {k: v for k, v in search_criteria.items() if v and v.strip()}
        
        if not active_criteria:
            raise HTTPException(status_code=400, detail="Au moins un critère de recherche est requis")
        
        logger.info(f"Unified search with criteria: {active_criteria}")
        
        # 1. PRIORITÉ: Essayer l'API D&B en premier
        # 1a. Si DUNS fourni, essayer directement l'API Company Profile
        if request.duns:
            try:
                logger.info(f"Attempting direct D&B Company Profile API for DUNS: {request.duns}")
                token = await get_cached_token()
                headers = {"Authorization": f"Bearer {token}"}
                
                # Essayer l'endpoint direct company profile
                async with httpx.AsyncClient(timeout=30.0) as client:
                    # Essayer différents endpoints pour le DUNS
                    endpoints_to_try = [
                        f"{DNB_API_BASE}/v1/data/duns/{request.duns}?blockIDs=companyinfo_L1_v1",
                        f"{DNB_API_BASE}/v1/data/duns/{request.duns}?blockIDs=businessinfo_L1_v1", 
                        f"{DNB_API_BASE}/v1/data/duns/{request.duns}",
                    ]
                    
                    for endpoint in endpoints_to_try:
                        try:
                            logger.info(f"Trying D&B endpoint: {endpoint}")
                            response = await client.get(endpoint, headers=headers)
                            
                            if response.status_code == 200:
                                logger.info(f"SUCCESS: Found company data via direct D&B API")
                                data = response.json()
                                
                                # Parser les données D&B directement
                                org = data.get("organization", {})
                                if org:
                                    result = {
                                        "duns": request.duns,
                                        "company_name": org.get("primaryName", ""),
                                        "legal_name": org.get("legalName", ""),
                                        "primary_address": {
                                            "street": org.get("primaryAddress", {}).get("streetAddress", {}).get("line1", ""),
                                            "city": org.get("primaryAddress", {}).get("addressLocality", {}).get("name", ""),
                                            "state": org.get("primaryAddress", {}).get("addressRegion", {}).get("name", ""),
                                            "postal_code": org.get("primaryAddress", {}).get("postalCode", ""),
                                            "country": org.get("primaryAddress", {}).get("addressCountry", {}).get("name", ""),
                                            "is_registered": org.get("primaryAddress", {}).get("isRegisteredAddress", False)
                                        },
                                        "mailing_address": {
                                            "street": org.get("mailingAddress", {}).get("streetAddress", {}).get("line1", "") if org.get("mailingAddress") else "",
                                            "city": org.get("mailingAddress", {}).get("addressLocality", {}).get("name", "") if org.get("mailingAddress") else "",
                                            "state": org.get("mailingAddress", {}).get("addressRegion", {}).get("name", "") if org.get("mailingAddress") else "",
                                            "postal_code": org.get("mailingAddress", {}).get("postalCode", "") if org.get("mailingAddress") else "",
                                            "country": org.get("mailingAddress", {}).get("addressCountry", {}).get("name", "") if org.get("mailingAddress") else ""
                                        },
                                        # Garde la compatibilité avec l'ancien format
                                        "address": {
                                            "street": org.get("primaryAddress", {}).get("streetAddress", {}).get("line1", ""),
                                            "city": org.get("primaryAddress", {}).get("addressLocality", {}).get("name", ""),
                                            "state": org.get("primaryAddress", {}).get("addressRegion", {}).get("name", ""),
                                            "postal_code": org.get("primaryAddress", {}).get("postalCode", ""),
                                            "country": org.get("primaryAddress", {}).get("addressCountry", {}).get("name", "")
                                        },
                                        "phone": org.get("telephone", [{}])[0].get("telephoneNumber", "") if org.get("telephone") else "",
                                        "industry": org.get("primaryIndustryCode", {}).get("usSicV4Description", ""),
                                        "website": org.get("websiteAddress", [{}])[0].get("url", "") if org.get("websiteAddress") else "",
                                        "operating_status": org.get("dunsControlStatus", {}).get("operatingStatus", {}).get("description", ""),
                                        "is_marketable": org.get("dunsControlStatus", {}).get("isMarketable", True),
                                        "business_type": org.get("organizationType", {}).get("description", "") if org.get("organizationType") else "",
                                        "registration_numbers": [
                                            {
                                                "number": reg.get("registrationNumber", ""),
                                                "type": reg.get("typeDescription", ""),
                                                "class": reg.get("registrationNumberClass", {}).get("description", ""),
                                                "is_preferred": reg.get("isPreferredRegistrationNumber", False),
                                                "location": reg.get("registrationLocation", "")
                                            } for reg in org.get("registrationNumbers", [])
                                        ] if org.get("registrationNumbers") else [],
                                        
                                        # Ranking élevé pour correspondance directe D&B
                                        "match_grade": 100,
                                        "confidence_code": 10,
                                        "ranking_info": {
                                            "match_grade": 100,
                                            "confidence_code": 10,
                                            "confidence_description": "Correspondance directe D&B",
                                            "match_quality": "Parfaite",
                                            "is_high_confidence": True,
                                            "is_recommended": True
                                        },
                                        
                                        "search_criteria": active_criteria,
                                        "data_source": "D&B Direct API"
                                    }
                                    
                                    # Cache le résultat
                                    try:
                                        business_partner = BusinessPartnerInfo(
                                            duns=request.duns,
                                            company_name=result["company_name"],
                                            legal_name=result["legal_name"],
                                            search_criteria=active_criteria
                                        )
                                        await db.business_partners.update_one(
                                            {"duns": request.duns},
                                            {"$set": business_partner.model_dump()},
                                            upsert=True
                                        )
                                    except Exception as cache_error:
                                        logger.warning(f"Cache error: {str(cache_error)}")
                                    
                                    query_text = ", ".join([f"{k}: {v}" for k, v in active_criteria.items() if v])
                                    return SearchResult(
                                        results=[result],
                                        total_count=1,
                                        search_query=f"{query_text} (Source: D&B Direct API)",
                                        search_criteria=active_criteria
                                    )
                            
                            elif response.status_code == 404:
                                logger.info(f"D&B endpoint {endpoint} returned 404")
                                continue
                            else:
                                logger.warning(f"D&B endpoint {endpoint} returned {response.status_code}: {response.text}")
                                continue
                                
                        except Exception as e:
                            logger.warning(f"Error with D&B endpoint {endpoint}: {str(e)}")
                            continue
                
                logger.info("All direct D&B endpoints failed, trying Match and Clean")
                
            except Exception as e:
                logger.error(f"Error in direct D&B API: {str(e)}")
        
        # 1b. Essayer l'API D&B Match and Clean
        dnb_results = await try_dnb_match_and_clean(request)
        if dnb_results:
            logger.info(f"Found {len(dnb_results)} results from D&B Match and Clean API")
            
            # Les résultats sont déjà des dictionnaires avec ranking
            query_parts = []
            for key, value in active_criteria.items():
                if value:
                    query_parts.append(f"{key}: {value}")
            query_text = ", ".join(query_parts)
            
            return SearchResult(
                results=dnb_results,
                total_count=len(dnb_results),
                search_query=f"{query_text} (Source: D&B Match & Clean API)",
                search_criteria=active_criteria
            )
        
        # 1c. Si nous avons un identifiant national, chercher dans les données cached
        if request.national_id:
            logger.info(f"Searching in cached data for national ID: {request.national_id}")
            cached_results = await search_by_registration_number(request.national_id, request.country)
            if cached_results:
                logger.info(f"Found {len(cached_results)} results from cached registration numbers")
                
                query_parts = []
                for key, value in active_criteria.items():
                    if value:
                        query_parts.append(f"{key}: {value}")
                query_text = ", ".join(query_parts)
                
                return SearchResult(
                    results=cached_results,
                    total_count=len(cached_results),
                    search_query=f"{query_text} (Source: Cache D&B par numéro d'enregistrement)",
                    search_criteria=active_criteria
                )
        
        # 2. FALLBACK: Utiliser les données mock avec simulation de ranking
        logger.info("D&B Match and Clean API returned no results, using mock data with simulated ranking")
        mock_results = create_mock_company_data(request)
        
        # Vérifier si nous avons des résultats mock
        if not mock_results:
            logger.info("No mock data matches found either")
            return SearchResult(
                results=[],
                total_count=0,
                search_query=f"No results found for criteria: {', '.join([f'{k}: {v}' for k, v in active_criteria.items()])}",
                search_criteria=active_criteria
            )
        
        # Ajouter des informations de ranking simulées aux données mock
        results_dict = []
        for i, company in enumerate(mock_results):
            # Simuler des scores de confiance basés sur la précision de la correspondance
            confidence_score = 10 if request.duns == company.duns else (9 - i)  # Plus haut pour correspondance exacte
            match_grade = 95 if request.duns == company.duns else (90 - i * 5)
            
            # Ajouter les informations de ranking
            company_dict = company.model_dump()
            company_dict.update({
                "match_grade": match_grade,
                "confidence_code": confidence_score,
                "ranking_info": {
                    "match_grade": match_grade,
                    "confidence_code": confidence_score,
                    "confidence_description": get_confidence_description(confidence_score),
                    "match_quality": get_match_quality(match_grade),
                    "is_high_confidence": confidence_score >= 8,
                    "is_recommended": confidence_score >= 6
                },
                "data_source": "Mock Data (avec ranking simulé)"
            })
            results_dict.append(company_dict)
        
        # Trier par ranking (confidence_code puis match_grade)
        results_dict.sort(key=lambda x: (x.get("confidence_code", 0), x.get("match_grade", 0)), reverse=True)
        
        # Créer une requête textuelle pour l'affichage
        query_parts = []
        for key, value in active_criteria.items():
            if value:
                query_parts.append(f"{key}: {value}")
        query_text = ", ".join(query_parts)
        
        return SearchResult(
            results=results_dict,
            total_count=len(results_dict),
            search_query=f"{query_text} (Source: Mock Data)",
            search_criteria=active_criteria
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in unified search: {str(e)}")
        raise HTTPException(status_code=500, detail="Search error")

@api_router.post("/company-profile-extended", response_model=ExtendedBusinessPartnerInfo)
async def get_extended_company_profile(request: DUNSRequest):
    """Get detailed company profile with ALL D&B Company Info L1 data"""
    try:
        logger.info(f"Extended company profile request for DUNS: {request.duns}")
        
        # Essayer l'API D&B en premier
        token = await get_cached_token()
        headers = {"Authorization": f"Bearer {token}"}
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                f"{DNB_API_BASE}/v1/data/duns/{request.duns}",
                headers=headers,
                params={"blockIDs": "companyinfo_L1_v1"}
            )
            
            if response.status_code == 200:
                data = response.json()
                
                # Parser avec toutes les données
                extended_partner = parse_complete_dnb_data(data, request.duns, {"duns": request.duns})
                
                # Cache le résultat étendu
                await db.extended_business_partners.update_one(
                    {"duns": request.duns},
                    {"$set": extended_partner.model_dump()},
                    upsert=True
                )
                
                logger.info(f"Successfully retrieved extended data for DUNS: {request.duns}")
                return extended_partner
            
            elif response.status_code == 404:
                raise HTTPException(status_code=404, detail=f"Company with DUNS {request.duns} not found")
            else:
                logger.error(f"D&B API request failed: {response.status_code} - {response.text}")
                raise HTTPException(status_code=response.status_code, detail="D&B API request failed")
                
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving extended company profile: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@api_router.post("/company-profile", response_model=BusinessPartnerInfo)
async def get_company_profile(request: DUNSRequest):
    """Get detailed company profile by DUNS number"""
    try:
        # Utiliser la recherche unifiée
        unified_request = UnifiedSearchRequest(duns=request.duns)
        search_result = await unified_search(unified_request)
        
        if search_result.total_count == 0:
            raise HTTPException(status_code=404, detail=f"Company with DUNS {request.duns} not found")
        
        return BusinessPartnerInfo(**search_result.results[0])
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving company profile: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@api_router.post("/company-search", response_model=SearchResult)
async def search_companies(request: CompanySearchRequest):
    """Search for companies by name (legacy endpoint)"""
    try:
        # Utiliser la recherche unifiée
        unified_request = UnifiedSearchRequest(
            company_name=request.name,
            country=request.country
        )
        return await unified_search(unified_request)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error searching companies: {str(e)}")
        raise HTTPException(status_code=500, detail="Search error")

@api_router.get("/cached-companies", response_model=List[BusinessPartnerInfo])
async def get_cached_companies():
    """Get all cached company profiles"""
    try:
        cached_companies = await db.business_partners.find().sort("last_updated", -1).to_list(100)
        return [BusinessPartnerInfo(**company) for company in cached_companies]
    except Exception as e:
        logger.error(f"Error retrieving cached companies: {str(e)}")
        raise HTTPException(status_code=500, detail="Error retrieving cached data")

@api_router.get("/cached-companies-extended", response_model=List[ExtendedBusinessPartnerInfo])
async def get_cached_extended_companies():
    """Get all cached extended company profiles"""
    try:
        cached_companies = await db.extended_business_partners.find().sort("last_updated", -1).to_list(100)
        return [ExtendedBusinessPartnerInfo(**company) for company in cached_companies]
    except Exception as e:
        logger.error(f"Error retrieving cached extended companies: {str(e)}")
        raise HTTPException(status_code=500, detail="Error retrieving cached extended data")

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()