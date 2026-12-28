# usage: mk_live_html.py <prev_page.html> <data.json> <out.html>  -> prev page with its report-data block replaced
import re,sys,json
h=open(sys.argv[1]).read(); d=json.load(open(sys.argv[2]))
body=json.dumps(d,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
pat=re.compile(r'(<script id="report-data" type="application/json">)(.*?)(</script>)',re.S)
assert pat.search(h),'no report-data block'
open(sys.argv[3],'w').write(pat.sub(lambda m:m.group(1)+body+m.group(3),h,count=1))
print('wrote',sys.argv[3])
