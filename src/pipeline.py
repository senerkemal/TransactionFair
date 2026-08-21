import duckdb
import logging
import os

# Loglama ayarları
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def run_sql_file(con, filepath):
    """Verilen SQL dosyasını okur ve DuckDB bağlantısı üzerinden çalıştırır."""
    with open(filepath, 'r', encoding='utf-8') as file:
        sql_script = file.read()
    con.execute(sql_script)

def main():
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(project_root, 'data')
    sql_dir = os.path.join(project_root, 'sql')
    output_dir = os.path.join(project_root, 'output')

    # Dosya yolları kontrolü
    transactions_path = os.path.join(data_dir, 'transactions.csv')
    cards_path = os.path.join(data_dir, 'cards.csv')

    if not os.path.exists(transactions_path) or not os.path.exists(cards_path):
        logging.error("Kritik veri dosyaları 'data' klasöründe bulunamadı!")
        return

    logging.info("DuckDB in-memory veritabanı başlatılıyor...")
    con = duckdb.connect(database=':memory:')
    con.execute(f"SET File_Search_Path='{project_root}'")

    # PART 1: Data Cleaning
    logging.info("Bölüm 1: Veri kalitesi kuralları uygulanıyor ve 'stg_transactions' tablosu oluşturuluyor...")
    cleaning_sql_path = os.path.join(sql_dir, '01_data_cleaning.sql')
    try:
        run_sql_file(con, cleaning_sql_path)
        row_count = con.execute("SELECT COUNT(*) FROM stg_transactions").fetchone()[0]
        logging.info(f"Temizleme başarılı! 'stg_transactions' tablosunda {row_count} geçerli satır var.")
    except Exception as e:
        logging.error(f"Veri temizleme sırasında hata: {e}")
        return

    # PART 2: Feature Generation
    logging.info("Bölüm 2: Tarihsel özellikler hesaplanıyor (Bu işlem veri boyutuna göre birkaç saniye sürebilir)...")
    feature_sql_path = os.path.join(sql_dir, '02_feature_generation.sql')
    try:
        run_sql_file(con, feature_sql_path)
        
        # Sonuçları dışa aktarma (LOAD)
        output_file = os.path.join(output_dir, 'historical_features.csv')
        logging.info(f"Sonuçlar dışa aktarılıyor: {output_file}")
        
        con.execute(f"""
            COPY (
                SELECT * 
                FROM historical_features 
                ORDER BY customer_id, event_time
            ) 
            TO '{output_file}' (HEADER, DELIMITER ',');
        """)
        logging.info("Boru hattı (Pipeline) başarıyla tamamlandı! Çıktı dosyanız 'output' klasöründe hazır.")
        
    except Exception as e:
        logging.error(f"Özellik hesaplama sırasında hata: {e}")
        return

if __name__ == "__main__":
    main()
