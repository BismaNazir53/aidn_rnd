import time
import subprocess
from datetime import datetime
import os
os.system('color 5')

while True:
    # Current date will be given to all scripts from here
    current_date = datetime.now().strftime("%Y:%m:%d %H")
    print("current_date",current_date)

    # subprocess.call(['py', 'inactive_user.py'])
    # time.sleep(2 * 60)

    # subprocess.call(['py', 'daily_tips.py'])
    # time.sleep(2 * 60)

    # subprocess.call(['py', 'profile_remainder.py'])
    # time.sleep(2 * 60)

    # subprocess.call(['py', 'blood_test_alert.py'])
    
    subprocess.call(['py', 'cron_jobs/mini_summaries.py'])
    time.sleep(2 * 60)
    print('Going to Sleep, Good night!')

    # Sleep for 24 hours
    time.sleep(6 * 60 * 60)