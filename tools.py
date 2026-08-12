from langchain_core.tools import tool
from pydantic import BaseModel, Field, field_validator, ConfigDict, ValidationError
import ipaddress
import requests
import json
import os
import vt
from dotenv import load_dotenv
load_dotenv()

vt_key = os.getenv('VT_KEY')










class ResultOutput(BaseModel):
    """Structured output."""
    answer: str = Field(description="Result of the workflow")
    confidence: str = Field(description="Confidence about result")
    sources: str = Field(description="Used sources")

            

class HashInput(BaseModel):
    """Parameters for hash lookup on virustotal."""
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    sha256: str = Field(description='SHA256 sum to check (example, "e1105070ba828007508566e28a2b8d4c65d192e9eaf3b7868382b7cae747b397")')

    @field_validator('sha256')
    @classmethod
    def sha256_not_empty(cls, v: str) -> str:
        if len(v) != 64 or not all(c in '0123456789abcdef' for c in v.lower()):
            raise ValueError('Invalid SHA-256 hash format')
        return v.lower()


class IpInput(BaseModel):
    """Parameters for ip lookup on virustotal. """
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    ips: list = Field(description="List of IP adresses to check (example, ['142.251.183.94', '52.111.236.24', '52.111.236.25', '52.111.243.25', '52.111.243.26'])")

    @field_validator('ips')
    @classmethod
    def ip_ok(cls, v: list) -> list:
        for i in v:
            ipaddress.ip_address(i)
        return v



@tool(args_schema=HashInput)
def get_hash_cti(sha256) -> dict:
    """Get cyber threat info based on hash

    Use this tools when need find cyber threat intelligence based on hash

    Args:
        sha256: File hash.

    Returns:
        Dict with result form virustotal.
    """

    #url = f"https://www.virustotal.com/api/v3/files/{sha256}"
#
    #headers = {
    #    "accept": "application/json",
    #    "x-apikey": f"{vt_key}"
    #}
#
    #vt_data = json.loads(requests.get(url, headers=headers).text)
    vt_data = {}
    with vt.Client(vt_key) as client:
        vt_data = client.get_object(f"/files/{sha256}")
        
    return {'malicious': vt_data.last_analysis_stats['malicious']}


    # Tool test
#result = get_hash_cti.invoke({'sha256': 'e1105070ba828007508566e28a2b8d4c65d192e9eaf3b7868382b7cae747b397'})
#print(f'Virustotal: {result}')



#try:
#   HashInput(sha256='123')
#except Exception as e:
#    print(f'Validation error (expected): {e}')





    # ── Tool з Pydantic-схемою ───────────────────────────────────────
@tool(args_schema=HashInput)
def get_hash_ip(sha256) -> list:
    """Get info about correlated ip addresses if hash is malicious

    Use this tools when need to find correlated ips for malicious hash

    Args:
        sha256: File hash.

    Returns:
        List with ip addresses.
    """
    # Mock-дані (у реальному проєкті — API-виклик)
    url = f"https://www.virustotal.com/api/v3/files/{sha256}/relationships/contacted_ips"

    headers = {
        "accept": "application/json",
        "x-apikey": f"{vt_key}"
    }

    vt_ips = json.loads(requests.get(url, headers=headers).text)

    return [ip['id'] for ip in vt_ips['data']]




#  TEST
#result_hash_ip = get_hash_ip.invoke({'sha256': 'd9bf8d5be73ce064b6df664d48b1e1bb5e5d4592050e9046f6ebf74602628f69'})
#print(f'Virustotal: {result_hash_ip}')





def check_ip(ip):
    url = f"https://www.virustotal.com/api/v3/ip_addresses/{ip}"

    headers = {
        "accept": "application/json",
        "x-apikey": f"{vt_key}"
    }
    vt_data = json.loads(requests.get(url, headers=headers).text)
    return {'malicious': vt_data['data']['attributes']['last_analysis_stats']['malicious']}











@tool(args_schema=IpInput)
def get_ip_cti(ips) -> dict:
    """Get cyber threat info about ip addresses

    Use this tools when need find cyber threat intelligence about correlated ip for malicious hash

    Args:
        ips: List of ip addresses.

    Returns:
        List cyber threat intell about ip addresses.
    """

    ip_data = {}
    for ip in ips:
        ip_data[ip] = check_ip(ip)


    return ip_data






#test_list = ['52.111.236.24', '52.111.236.25', '52.111.243.25', '52.111.243.26', '83.143.112.17']
#
#
#
#
#result_ip_cti = get_ip_cti.invoke({'ips': test_list})
#print(result_ip_cti)
#
#
##test_ip_v2
#test_list = ['52.111.236.24', '452.111.236.25', '52.111.243.25', '52.111.243.26', '83.143.112.17']
#result_ip_cti = get_ip_cti.invoke({'ips': test_list})
#print(result_ip_cti)