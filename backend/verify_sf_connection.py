from app.services.salesforce_service import SalesforceService

def verify_connection():
    print("Testing Salesforce Connection (JWT Flow)...")
    try:
        # Initialize Service (will auto-login via JWT since no token passed)
        service = SalesforceService()
        
        if service.sf:
            print(f"✅ Logic: Login Successful (Instance: {service.sf.sf_instance})")
            
            print("Testing Metadata Fetch (Account)...")
            meta = service.get_object_metadata("Account")
            print(f"✅ Metadata: Fetched {len(meta['fields'])} fields for Account")
            return True
        else:
            print("❌ Login Failed: Client not initialized")
            return False
            
    except Exception as e:
        print(f"❌ Connection Failed: {str(e)}")
        return False

if __name__ == "__main__":
    verify_connection()
