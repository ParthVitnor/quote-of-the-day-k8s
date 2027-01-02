"""
Quote rotation script for Quote of the Day.
Selects the next quote sequentially and sets it as today's quote.
Runs daily as a Kubernetes CronJob.
"""
import os
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

# Add parent directory to path to import app modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import get_db_context
from app.models import Quote, DailyQuote
from app.config import settings


def rotate_quote():
    """Select next quote sequentially and set as today's quote."""
    # Get today's date in configured timezone
    tz = ZoneInfo(settings.TIMEZONE)
    today = datetime.now(tz).date()
    
    with get_db_context() as db:
        # Get total number of quotes
        total_quotes = db.query(Quote).count()
        
        if total_quotes == 0:
            print("Error: No quotes in database")
            sys.exit(1)
        
        # Get last used quote_id from daily_quote table
        last_daily = db.query(DailyQuote).order_by(DailyQuote.date.desc()).first()
        
        if last_daily:
            # Get next quote (last_id + 1)
            last_quote_id = last_daily.quote_id
            next_quote = db.query(Quote).filter(Quote.id > last_quote_id).order_by(Quote.id).first()
            
            # If at end, loop back to first quote
            if not next_quote:
                next_quote = db.query(Quote).order_by(Quote.id).first()
        else:
            # First time running, start with first quote
            next_quote = db.query(Quote).order_by(Quote.id).first()
        
        # Check if today already has a quote
        existing_daily = db.query(DailyQuote).filter(DailyQuote.date == today).first()
        
        if existing_daily:
            # Update existing entry
            # This happens if someone opened the page before this job ran, or if the
            # script is run again. The earlier quote is replaced and so skipped.
            existing_daily.quote_id = next_quote.id
        else:
            # Insert new entry
            new_daily = DailyQuote(quote_id=next_quote.id, date=today)
            db.add(new_daily)
        
        db.commit()
        
        print(f"Set quote for today: '{next_quote.text[:50]}...' by {next_quote.author}")


if __name__ == "__main__":
    try:
        rotate_quote()
    except Exception as e:
        print(f"Error during rotation: {e}")
        sys.exit(1)
