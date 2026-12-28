"""Read public France Central retail meters, without Azure credentials."""
import json
from urllib.parse import urlencode
from urllib.request import urlopen

for service in ('Azure Container Apps', 'Container Apps', 'Container Registry', 'Azure Container Registry', 'Log Analytics'):
    query = f"armRegionName eq 'francecentral' and serviceName eq '{service}' and priceType eq 'Consumption'"
    url = 'https://prices.azure.com/api/retail/prices?' + urlencode({'currencyCode': "'GBP'", '$filter': query})
    with urlopen(url, timeout=30) as response:
        data = json.load(response)
    for item in data['Items']:
        if 'Registry' not in service or 'Basic' in item['skuName']:
            print(service, *(item[k] for k in ('meterName', 'unitOfMeasure', 'currencyCode', 'retailPrice', 'effectiveStartDate')))
    if data.get('NextPageLink'):
        raise RuntimeError('Incomplete meter listing')
