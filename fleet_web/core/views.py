import os
import io
import base64
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from django.shortcuts import render
from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.core.paginator import Paginator

def generate_graph(data):
    if 'fuel_used' not in data.columns: 
        return None
    plt.figure()
    data['fuel_used'].head(10).plot(kind='bar')
    buffer = io.BytesIO()
    plt.savefig(buffer, format='png')
    buffer.seek(0)
    graph = base64.b64encode(buffer.getvalue()).decode()
    buffer.close()
    plt.close()
    return graph

def anomaly_graph(data):
    if 'anomaly_type' not in data.columns:
        return None
    counts = data['anomaly_type'].value_counts()
    if counts.empty:
        return None
    plt.figure(figsize=(10,6))
    counts.plot(kind='bar')
    plt.title('Anomaly Distribution (Detected Irregular Events)')
    plt.xlabel('Anomaly Type')
    plt.ylabel('Count')
    plt.xticks(rotation=30, ha='right')
    plt.tight_layout()
    buffer = io.BytesIO()
    plt.savefig(buffer, format='png')
    buffer.seek(0)
    graph = base64.b64encode(buffer.getvalue()).decode()
    buffer.close()
    plt.close()
    return graph

def cost_graph(data):
    if 'fuel_cost' not in data.columns or 'vehicle_type' not in data.columns: 
        return None
    cost_data = pd.to_numeric(data['fuel_cost'], errors='coerce')
    grouped = cost_data.groupby(data['vehicle_type']).sum()
    if grouped.empty:
        return None
    plt.figure()
    grouped.plot(kind='bar') 
    plt.title('Total Fuel Cost by Vehicle Type (₹)')
    plt.xlabel('Vehicle Type')
    plt.ylabel('Fuel Cost (₹)')
    buffer = io.BytesIO()
    plt.savefig(buffer, format='png')
    buffer.seek(0)
    graph = base64.b64encode(buffer.getvalue()).decode()
    buffer.close()
    plt.close()
    return graph

def fuel_type_graph(data):
    if 'fuel_type' not in data.columns:
        return None
    counts = data['fuel_type'].value_counts()
    if counts.empty:
        return None
    plt.figure()
    counts.plot(kind='pie', autopct='%1.1f%%')
    plt.title('Fuel Type Distribution (Percentage Share)')
    plt.ylabel('')
    buffer = io.BytesIO()
    plt.savefig(buffer, format='png')
    buffer.seek(0)
    graph = base64.b64encode(buffer.getvalue()).decode()
    buffer.close()
    plt.close()
    return graph

def render_graph_to_base64(fig):
    try:
        buf = io.BytesIO() 
        fig.savefig(buf, format='png', bbox_inches='tight')
        buf.seek(0)
        img_base64 = base64.b64encode(buf.read()).decode('utf-8')
        plt.close(fig)
        return img_base64
    except Exception as e:
        print("RENDER ERROR:", e)
        plt.close(fig)
        return None

def download_csv(request):
    file_path = os.path.join(settings.BASE_DIR, "fleet_data.csv")
    if not os.path.exists(file_path):
        return HttpResponse('File not found')
    df = pd.read_csv(file_path)
    df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_")
    if 'fuel_type' in df.columns:
        df['fuel_type'] = df['fuel_type'].str.capitalize()
    if 'vehicle_type' in df.columns:
        df['vehicle_type'] = df['vehicle_type'].str.capitalize()
    if 'anomaly_type' in df.columns:
        df['anomaly_type'] = df['anomaly_type'].str.lower().replace({
            'normal': 'Normal Operation',
            'fuelcost spike': 'Fuel Cost Spike',
            'high usage': 'High Fuel Usage',
            'distance anomaly': 'Distance Anomaly'
        })
    if 'date' in df.columns: 
        df['date'] = pd.to_datetime(df['date'], errors='coerce')
    vehicle_type = request.GET.get('vehicle_type')
    fuel_type = request.GET.get('fuel_type')
    search = request.GET.get('search')
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    
    if start_date: 
        df = df[df['date'] >= start_date]
    if end_date: 
        df = df[df['date'] <= end_date]
    if vehicle_type:
        df = df[df['vehicle_type'] == vehicle_type]
    if fuel_type:
        df = df[df['fuel_type'] == fuel_type]
    if search:
        df = df[df['vehicle_id'].astype(str).str.contains(search, case=False)]
        
    if 'date' in df.columns:
        df['date'] = df['date'].dt.strftime('%Y-%m-%d').astype(str).replace('NaT', '')
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="filtered_data.csv"'
    df.to_csv(path_or_buf=response, index=False)
    return response

def route_graph(data):
    try:
        if 'route' not in data.columns:
            return None
        plt.figure()
        data.groupby('route')['fuel_used'].sum().sort_values(ascending=False).head(10).plot(kind='bar')
        plt.title('Top Routes by Fuel Consumption (Litres)')
        plt.xlabel('Route')
        plt.ylabel('Fuel Used (Litres)')
        buffer = io.BytesIO()
        plt.savefig(buffer, format='png', bbox_inches='tight')
        buffer.seek(0)
        graph = base64.b64encode(buffer.getvalue()).decode()
        plt.close()
        return graph
    except Exception as e:
        return None

def driver_graph(data):
    try: 
        if 'driver_name' not in data.columns:
            return None
        plt.figure()
        data.groupby('driver_name')['fuel_used'].sum().sort_values(ascending=False).head(10).plot(kind='bar')
        plt.title('Driver-wise Fuel Usage (Total Litres)')
        plt.xlabel('Driver Name')
        plt.ylabel('Fuel Used (Litres)')
        buffer = io.BytesIO()
        plt.savefig(buffer, format='png', bbox_inches='tight')
        buffer.seek(0)
        graph = base64.b64encode(buffer.getvalue()).decode()
        plt.close()
        return graph
    except Exception as e:
        return None

def efficiency_graph(data):
    try:
        plt.figure()
        data_copy = data.copy()
        if 'distance_travelled' in data_copy.columns and 'fuel_used' in data_copy.columns:
            data_copy['mileage'] = data_copy['distance_travelled'] / data_copy['fuel_used']
            data_copy['mileage'] = data_copy['mileage'].replace([float('inf'), -float('inf')], 0).fillna(0)
            data_copy.groupby('vehicle_id')['mileage'].mean().sort_values(ascending=False).head(10).plot(kind='bar')
            plt.title('Vehicle Efficiency Ranking (km/L)')
            plt.xlabel('Vehicle ID')
            plt.ylabel('Mileage (km/L)')
            buffer = io.BytesIO()
            plt.savefig(buffer, format='png', bbox_inches='tight')
            buffer.seek(0)
            graph = base64.b64encode(buffer.getvalue()).decode()
            plt.close()
            return graph
    except Exception as e:
        return None

def index(request):
    context = {
        'error': None, 'total_fuel': 0, 'avg_mileage': 0, 'total_cost': 0,
        'graph1': None, 'graph2': None, 'graph3': None, 'graph4': None,
        'graph5': None, 'graph6': None,
    }
    try:
        csv_path = os.path.join(settings.BASE_DIR, 'fleet_data.csv')
        if not os.path.exists(csv_path):
            context['error'] = "Dataset fleet_data.csv not found in the root folder."
            return render(request, 'index.html', context)
        df = pd.read_csv(csv_path)
        df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_")
        if 'fuel_type' in df.columns:
            df['fuel_type'] = df['fuel_type'].str.capitalize()
        if 'vehicle_type' in df.columns:
            df['vehicle_type'] = df['vehicle_type'].str.capitalize()
        if 'anomaly_type' in df.columns:
            df['anomaly_type'] = df['anomaly_type'].str.lower().replace({
                'normal': 'Normal Operation',
                'fuelcost spike': 'Fuel Cost Spike',
                'high usage': 'High Fuel Usage',
                'distance anomaly': 'Distance Anomaly'
            })
            
        if 'distance_travelled' not in df.columns or 'fuel_used' not in df.columns:
            context['error'] = "Dataset is missing 'distance_travelled' or 'fuel_used' columns."
            return render(request, 'index.html', context)
            
        df['mileage'] = df['distance_travelled'] / df['fuel_used']
        df['mileage'] = df['mileage'].replace([float('inf'), -float('inf')], 0).fillna(0)
        
        vehicle_filter = request.GET.get('vehicle_type')
        fuel_filter = request.GET.get('fuel_type')
        search = request.GET.get('search')
        start_date = request.GET.get('start_date')
        end_date = request.GET.get('end_date')
        
        filtered_df = df.copy()
        if 'date' in filtered_df.columns:
            filtered_df['date'] = pd.to_datetime(filtered_df['date'], errors='coerce')
        if start_date:
            filtered_df = filtered_df[filtered_df['date'] >= start_date]
        if end_date:
            filtered_df = filtered_df[filtered_df['date'] <= end_date]
        if vehicle_filter:
            filtered_df = filtered_df[filtered_df['vehicle_type'] == vehicle_filter]
        if fuel_filter:
            filtered_df = filtered_df[filtered_df['fuel_type'] == fuel_filter]
        if search:
            filtered_df = filtered_df[filtered_df['vehicle_id'].astype(str).str.contains(search, case=False)]
            
        if 'date' in filtered_df.columns: 
            filtered_df['date'] = filtered_df['date'].dt.strftime('%Y-%m-%d').astype(str).replace('NaT', '')
            
        context['total_fuel'] = round(filtered_df['fuel_used'].sum() if not filtered_df.empty else 0, 2)
        context['avg_mileage'] = round(filtered_df['mileage'].mean() if not filtered_df.empty else 0, 2)
        context['anomaly_count'] = len(filtered_df[filtered_df['anomaly_type'].str.lower() != 'normal operation']) if 'anomaly_type' in filtered_df.columns else 0
        
        try:
            if not filtered_df.empty:
                context['top_vehicle'] = filtered_df.groupby('vehicle_id')['fuel_used'].sum().idxmax()
            else:
                context['top_vehicle'] = "N/A"
        except:
            context['top_vehicle'] = "N/A"
            
        if 'fuel_cost' in df.columns:
            context['total_cost'] = round(filtered_df['fuel_cost'].sum() if not filtered_df.empty else 0, 2)
            
        if 'vehicle_id' in filtered_df.columns and 'fuel_used' in filtered_df.columns:
            top_10 = filtered_df.groupby('vehicle_id')['fuel_used'].sum().nlargest(10)
            if not top_10.empty:
                fig, _ = plt.subplots(figsize=(8, 4))
                top_10.plot(kind='bar', color='skyblue')
                plt.title("Top 10 Vehicles by Fuel Usage")
                plt.xlabel("Vehicle ID")
                plt.ylabel("Fuel Used (Litres)")
                plt.xticks(rotation=45)
                plt.tight_layout()
                context['graph1'] = render_graph_to_base64(fig)
                
        if 'vehicle_type' in filtered_df.columns and 'fuel_used' in filtered_df.columns:
            by_type = filtered_df.groupby('vehicle_type')['fuel_used'].sum()
            if not by_type.empty:
                fig, ax = plt.subplots(figsize=(8, 4))
                by_type.plot(kind='pie', ax=ax, autopct='%1.1f%%', startangle=90)
                ax.set_title("Fuel Usage by Vehicle Type (Total Litres Consumed)")
                ax.set_ylabel("")
                plt.tight_layout()
                context['graph2'] = render_graph_to_base64(fig)
                
        if 'date' in filtered_df.columns and 'fuel_used' in filtered_df.columns:
            try:
                temp_df = filtered_df.copy()
                temp_df['date'] = pd.to_datetime(temp_df['date']) 
                time_series = temp_df.groupby('date')['fuel_used'].sum()
                if not time_series.empty:
                    fig, ax = plt.subplots(figsize=(10, 4))
                    time_series.plot(kind='line', ax=ax, marker='o', color='orange')
                    ax.set_title("Fuel Usage Over Time")
                    ax.set_xlabel("Date")
                    ax.set_ylabel("Fuel Used (Litres)")
                    plt.grid(True, linestyle='--', alpha=0.7)
                    plt.tight_layout()
                    context['graph3'] = render_graph_to_base64(fig)
            except Exception:
                pass
                
        table_records = filtered_df.to_dict('records')
        for row in table_records:
            row.setdefault('anomaly_type', None)
            
        page_size = request.GET.get('size', 25)
        try:
            page_size = int(page_size)
        except ValueError:
            page_size = 25
        paginator = Paginator(table_records, page_size)
        page_number = request.GET.get('page')
        page_obj = paginator.get_page(page_number)
        
        context['graph4'] = anomaly_graph(filtered_df) 
        context['graph5'] = cost_graph(filtered_df)
        context['graph6'] = fuel_type_graph(filtered_df)
        context['graph7'] = route_graph(filtered_df)
        context['graph8'] = driver_graph(filtered_df)
        context['graph9'] = efficiency_graph(filtered_df)
        
        vehicle_types = df['vehicle_type'].unique() if 'vehicle_type' in df.columns else []
        fuel_types = df['fuel_type'].unique() if 'fuel_type' in df.columns else []
        
        context.update({
            'page_obj': page_obj,
            'table_data': table_records,
            'vehicle_types': vehicle_types,
            'fuel_types': fuel_types
        })
    except pd.errors.EmptyDataError:
        context['error'] = "The CSV file is empty."
    except Exception as e:
        context['error'] = f"An unexpected error occurred: {str(e)}"
    return render(request, 'index.html', context)

def generate_graph_detail(data, graph_type):
    plt.figure(figsize=(10,6))
    if graph_type == "fuel_type":
        data['fuel_type'].value_counts().plot(kind='pie', autopct='%1.1f%%')
        title = "Fuel Type Distribution (Percentage Share)"
        description = "This chart shows the proportion of fuel types used across the fleet."
    elif graph_type == "cost":
        data.groupby('vehicle_type')['fuel_cost'].sum().plot(kind='bar')
        title = "Total Fuel Cost by Vehicle Type (₹)"
        description = "Displays total fuel expenditure across different vehicle categories."
    elif graph_type == "anomaly": 
        data['anomaly_type'].value_counts().plot(kind='bar')
        title = "Anomaly Distribution (Detected Irregular Events)"
        description = "Shows frequency of detected anomalies such as fuel spikes."
        plt.xticks(rotation=30, ha='right')
        plt.tight_layout()
    else:
        title = "Graph"
        description = ""
        
    buffer = io.BytesIO()
    plt.title(title)
    plt.savefig(buffer, format='png')
    buffer.seek(0)
    graph = base64.b64encode(buffer.getvalue()).decode()
    return graph, title, description

def graph_detail(request, graph_type):
    file_path = os.path.join(settings.BASE_DIR, "fleet_data.csv")
    df = pd.read_csv(file_path)
    df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_")
    graph, title, description = generate_graph_detail(df, graph_type)
    return render(request, 'graph_detail.html', {
        'graph': graph, 'title': title, 'description': description
    })

def search_suggestions(request):
    query = request.GET.get('q', '') 
    file_path = os.path.join(settings.BASE_DIR, "fleet_data.csv")
    df = pd.read_csv(file_path)
    suggestions = df['vehicle_id'].astype(str).unique()
    filtered = [s for s in suggestions if query.lower() in s.lower()][:10]
    return JsonResponse(filtered, safe=False)
