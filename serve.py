"""Abre o coração interativo no navegador:  python serve.py [porta]"""
import http.server,os,sys,threading,webbrowser
root=os.path.join(os.path.dirname(os.path.abspath(__file__)),'web'); port=int(sys.argv[1]) if len(sys.argv)>1 else 8043
class H(http.server.SimpleHTTPRequestHandler):
    extensions_map={**http.server.SimpleHTTPRequestHandler.extensions_map,'.js':'text/javascript','.woff2':'font/woff2'}
    def __init__(s,*a): super().__init__(*a,directory=root)
    def end_headers(s): s.send_header('Cache-Control','no-cache'); super().end_headers()
    def log_message(s,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',port),H); url=f'http://localhost:{port}/'; print('Coração interativo em',url,'(Ctrl+C para encerrar)')
if '--no-open' not in sys.argv: threading.Timer(.5,webbrowser.open,[url]).start()
try: srv.serve_forever()
except KeyboardInterrupt: pass
