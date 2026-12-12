#!/usr/bin/env python3
import os, subprocess, sys
base=os.path.dirname(os.path.abspath(__file__))
# Run the legacy patch loader in its own process: its payload may terminate execution.
subprocess.run([sys.executable,os.path.join(base,"loader13.py")],check=True)
# v31: center the CDEK phone note paragraph (max-width 840px block was left-aligned).
subprocess.run([sys.executable,os.path.join(base,"center_fix.py"),sys.argv[1] if len(sys.argv)>1 else "site"],check=True)
# v32: disable the FormSubmit captcha interstitial on contact forms (_captcha=false).
subprocess.run([sys.executable,os.path.join(base,"form_fix.py"),sys.argv[1] if len(sys.argv)>1 else "site"],check=True)
subprocess.run([sys.executable,os.path.join(base,"publish_cnc.py")],check=True)
subprocess.run([sys.executable,os.path.join(base,"publish_manual.py")],check=True)
subprocess.run([sys.executable,os.path.join(base,"publish_shafts.py")],check=True)
subprocess.run([sys.executable,os.path.join(base,"publish_bushings.py")],check=True)
subprocess.run([sys.executable,os.path.join(base,"publish_laser.py")],check=True)
subprocess.run([sys.executable,os.path.join(base,"publish_flanges.py")],check=True)
subprocess.run([sys.executable,os.path.join(base,"publish_pulleys.py")],check=True)
subprocess.run([sys.executable,os.path.join(base,"publish_rollers.py")],check=True)
subprocess.run([sys.executable,os.path.join(base,"publish_new_articles.py")],check=True)
subprocess.run([sys.executable,os.path.join(base,'add_articles_menu.py'),sys.argv[1] if len(sys.argv)>1 else 'site'],check=True)
