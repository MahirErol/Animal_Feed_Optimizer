"""
Cattle Feed Ration Optimization Web Application

Flask-based web application for optimizing cattle feed rations
using linear programming to minimize costs while meeting nutritional requirements.
"""

from flask import Flask, render_template, request, jsonify, send_file
import pandas as pd
from io import BytesIO
import json
import os

from src.optimizer import FeedOptimizer

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['UPLOAD_FOLDER'] = 'uploads'

# Create upload folder if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)


def load_sample_data():
    """Load sample feed and cow type data."""
    sample_feeds = pd.DataFrame({
        'Feed': ['Yonca', 'Mısır', 'Arpa', 'Soya Küspesi', 'Buğday Samanı', 'Ayçiçeği Küspesi'],
        'Cost': [2.5, 1.8, 1.6, 3.2, 0.8, 2.8],
        'Protein': [18.0, 8.5, 11.0, 44.0, 4.0, 35.0],
        'Energy': [2.5, 3.2, 2.8, 2.2, 1.5, 2.4],
        'Calcium': [1.5, 0.3, 0.5, 0.3, 0.2, 0.4],
        'Category': ['Roughage', 'Concentrate', 'Concentrate', 'Concentrate', 'Roughage', 'Concentrate']
    })
    
    sample_cows = pd.DataFrame({
        'Type': ['Süt', 'Gebe', 'Besi'],
        'ProteinNeed': [16.0, 12.0, 14.0],
        'EnergyNeed': [2.8, 2.5, 3.0],
        'CalciumNeed': [0.8, 0.6, 0.5],
        'TotalFeedKG': [20.0, 18.0, 22.0],
        'Count': [50, 30, 40]
    })
    
    return sample_feeds, sample_cows


def parse_excel_file(file_path):
    """
    Parse uploaded Excel file and extract feed and cow type data.
    
    Args:
        file_path: Path to uploaded Excel file
    
    Returns:
        Tuple of (feeds_df, cow_types_df)
    
    Raises:
        ValueError: If required sheets or columns are missing
    """
    try:
        excel_file = pd.ExcelFile(file_path)
        
        # Check for required sheets
        required_sheets = ['Feed types', 'Cow types']
        available_sheets = excel_file.sheet_names
        
        # Try alternative sheet names (case-insensitive)
        sheet_mapping = {}
        for req_sheet in required_sheets:
            found = False
            for avail_sheet in available_sheets:
                if req_sheet.lower() == avail_sheet.lower():
                    sheet_mapping[req_sheet] = avail_sheet
                    found = True
                    break
            if not found:
                raise ValueError(f"Gerekli sayfa '{req_sheet}' bulunamadı. Mevcut sayfalar: {available_sheets}")
        
        # Read feed types sheet
        feeds_df = pd.read_excel(excel_file, sheet_name=sheet_mapping['Feed types'])
        
        # Read cow types sheet
        cow_types_df = pd.read_excel(excel_file, sheet_name=sheet_mapping['Cow types'])
        
        # Standardize column names (case-insensitive)
        feeds_df.columns = feeds_df.columns.str.strip()
        cow_types_df.columns = cow_types_df.columns.str.strip()
        
        # Map feed columns
        feed_col_mapping = {
            'feed': 'Feed',
            'cost': 'Cost',
            'protein': 'Protein',
            'energy': 'Energy',
            'calcium': 'Calcium'
        }
        for old_col, new_col in feed_col_mapping.items():
            if old_col in feeds_df.columns.str.lower():
                idx = feeds_df.columns.str.lower().get_loc(old_col)
                feeds_df.columns.values[idx] = new_col
        
        # Map cow type columns
        cow_col_mapping = {
            'type': 'Type',
            'proteinneed': 'ProteinNeed',
            'energyneed': 'EnergyNeed',
            'calciumneed': 'CalciumNeed',
            'totalfeedkg': 'TotalFeedKG',
            'count': 'Count'
        }
        for old_col, new_col in cow_col_mapping.items():
            if old_col in cow_types_df.columns.str.lower():
                idx = cow_types_df.columns.str.lower().get_loc(old_col)
                cow_types_df.columns.values[idx] = new_col
        
        return feeds_df, cow_types_df
        
    except Exception as e:
        raise ValueError(f"Excel dosyası okunurken hata: {str(e)}")


@app.route('/')
def index():
    """Ana sayfa."""
    return render_template('index.html')


@app.route('/optimization')
def optimization():
    """Optimizasyon sayfası."""
    return render_template('optimization.html')


@app.route('/api/sample-data', methods=['GET'])
def get_sample_data():
    """Örnek veriyi döndür."""
    try:
        feeds_df, cow_types_df = load_sample_data()
        return jsonify({
            'success': True,
            'feeds': feeds_df.to_dict('records'),
            'cows': cow_types_df.to_dict('records')
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/upload', methods=['POST'])
def upload_file():
    """Excel dosyası yükle ve parse et."""
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': 'Dosya bulunamadı'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'success': False, 'error': 'Dosya seçilmedi'}), 400
        
        # Save file temporarily
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
        file.save(file_path)
        
        # Parse Excel file
        feeds_df, cow_types_df = parse_excel_file(file_path)
        
        # Clean up
        os.remove(file_path)
        
        return jsonify({
            'success': True,
            'feeds': feeds_df.to_dict('records'),
            'cows': cow_types_df.to_dict('records')
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400


@app.route('/api/optimize', methods=['POST'])
def optimize():
    """Optimizasyon çalıştır."""
    try:
        app.logger.info(f"Optimize endpoint called. Content-Type: {request.content_type}")
        
        if not request.is_json:
            app.logger.warning("Request is not JSON")
            return jsonify({'success': False, 'error': 'JSON formatında veri bekleniyor'}), 400
        
        data = request.json
        if not data:
            app.logger.warning("No data in request")
            return jsonify({'success': False, 'error': 'Veri bulunamadı'}), 400
        
        feeds_data = data.get('feeds', [])
        cows_data = data.get('cows', [])
        
        app.logger.info(f"Received data - Feeds: {len(feeds_data)}, Cows: {len(cows_data)}")
        
        if not feeds_data or not cows_data:
            error_msg = f'Veri eksik. Yem sayısı: {len(feeds_data)}, İnek tipi sayısı: {len(cows_data)}'
            app.logger.warning(error_msg)
            return jsonify({'success': False, 'error': error_msg}), 400
        
        # Convert to DataFrames
        try:
            feeds_df = pd.DataFrame(feeds_data)
            cow_types_df = pd.DataFrame(cows_data)
            app.logger.info(f"DataFrames created. Feeds columns: {list(feeds_df.columns)}, Cows columns: {list(cow_types_df.columns)}")
        except Exception as e:
            error_msg = f'DataFrame oluşturma hatası: {str(e)}'
            app.logger.error(error_msg, exc_info=True)
            return jsonify({'success': False, 'error': error_msg}), 400
        
        # Validate column names
        required_feed_cols = ['Feed', 'Cost', 'Protein', 'Energy', 'Calcium', 'Category']
        missing_feed_cols = [col for col in required_feed_cols if col not in feeds_df.columns]
        if missing_feed_cols:
            error_msg = f'Yem verilerinde eksik kolonlar: {missing_feed_cols}. Mevcut kolonlar: {list(feeds_df.columns)}'
            app.logger.error(error_msg)
            return jsonify({'success': False, 'error': error_msg}), 400
        
        required_cow_cols = ['Type', 'ProteinNeed', 'EnergyNeed', 'CalciumNeed', 'TotalFeedKG', 'Count']
        missing_cow_cols = [col for col in required_cow_cols if col not in cow_types_df.columns]
        if missing_cow_cols:
            error_msg = f'İnek tipi verilerinde eksik kolonlar: {missing_cow_cols}. Mevcut kolonlar: {list(cow_types_df.columns)}'
            app.logger.error(error_msg)
            return jsonify({'success': False, 'error': error_msg}), 400
        
        # Create optimizer
        try:
            optimizer = FeedOptimizer(feeds_df, cow_types_df)
        except ValueError as e:
            return jsonify({'success': False, 'error': f'Doğrulama hatası: {str(e)}'}), 400
        
        # Build model
        try:
            optimizer.build_model()
        except Exception as e:
            return jsonify({'success': False, 'error': f'Model oluşturma hatası: {str(e)}'}), 500
        
        # Solve
        try:
            solution = optimizer.solve()
        except Exception as e:
            return jsonify({'success': False, 'error': f'Çözüm hatası: {str(e)}'}), 500
        
        if solution['status'] == 'Optimal':
            optimizer.solution = solution
            results = solution['results']
            
            # Prepare response
            feed_amounts = results['feed_amounts']
            summary_df = optimizer.get_summary()
            
            return jsonify({
                'success': True,
                'status': 'Optimal',
                'message': 'Optimizasyon başarıyla tamamlandı!',
                'results': {
                    'feed_amounts': feed_amounts.to_dict('index'),
                    'total_daily_cost': results['total_daily_cost'],
                    'cost_per_cow_type': results['cost_per_cow_type'],
                    'summary': summary_df.to_dict('records')
                }
            })
        else:
            return jsonify({
                'success': False,
                'status': solution['status'],
                'message': solution.get('message', 'Optimizasyon başarısız')
            }), 400
            
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        app.logger.error(f"Optimize error: {error_trace}")
        return jsonify({'success': False, 'error': f'Beklenmeyen hata: {str(e)}'}), 500


@app.route('/api/export', methods=['POST'])
def export_results():
    """Sonuçları Excel olarak export et."""
    try:
        data = request.json
        results = data.get('results', {})
        
        if not results:
            return jsonify({'success': False, 'error': 'Sonuç verisi yok'}), 400
        
        # Create Excel file
        output = BytesIO()
        
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            # Feed amounts sheet
            feed_amounts_df = pd.DataFrame(results['feed_amounts'])
            feed_amounts_df.to_excel(writer, sheet_name='Yem Miktarları')
            
            # Summary sheet
            summary_df = pd.DataFrame(results.get('summary', []))
            if not summary_df.empty:
                summary_df.to_excel(writer, sheet_name='Özet', index=False)
            
            # Cost summary sheet
            cost_data = {
                'İnek Tipi': list(results['cost_per_cow_type'].keys()),
                'Günlük Maliyet (TL)': list(results['cost_per_cow_type'].values())
            }
            cost_df = pd.DataFrame(cost_data)
            cost_df.loc[len(cost_df)] = ['TOPLAM', results['total_daily_cost']]
            cost_df.to_excel(writer, sheet_name='Maliyet Özeti', index=False)
        
        output.seek(0)
        
        return send_file(
            output,
            mimetype='application/vnd.openpyxl-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name='optimizasyon_sonuclari.xlsx'
        )
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
