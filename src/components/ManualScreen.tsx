import React, { useEffect, useState } from 'react';
import {
  Box,
  Container,
  Typography,
  styled,
  Card,
  Button,
  CircularProgress,
  Snackbar,
  Alert,
  LinearProgress,
} from '@mui/material';
import { useTranslation } from 'react-i18next';
import { useParams, useNavigate } from 'react-router-dom';
import { ManualMetadata } from '../services/api';
import { washingMachineMappings } from '../data/manualMappings';
import * as apiService from '../services/api';

const PageContainer = styled(Box)(({ theme }) => ({
  padding: theme.spacing(3),
  marginTop: '24px',
}));

const ManualCard = styled(Card)(({ theme }) => ({
  padding: theme.spacing(3),
  height: '100%',
  display: 'flex',
  flexDirection: 'column',
  transition: 'transform 0.2s ease-in-out, box-shadow 0.2s ease-in-out',
  background: theme.palette.mode === 'dark' 
    ? 'rgba(255, 255, 255, 0.03)' 
    : theme.palette.background.paper,
  border: `1px solid ${theme.palette.mode === 'dark' 
    ? 'rgba(255, 255, 255, 0.1)' 
    : 'rgba(0, 0, 0, 0.1)'}`,
  '&:hover': {
    transform: 'translateY(-4px)',
    boxShadow: theme.shadows[4],
    borderColor: theme.palette.primary.main,
  },
}));

const LoadingContainer = styled(Box)({
  display: 'flex',
  justifyContent: 'center',
  alignItems: 'center',
  minHeight: '200px',
});

// Helper function to determine product type based on model number
const getProductType = (model: string): string => {
  if (model.startsWith('WW')) return 'Front Load Washing Machine';
  if (model.startsWith('WA')) return 'Top Load Washing Machine';
  if (model.startsWith('WF')) {
    if (model.includes('K')) return 'Commercial Washing Machine';
    return 'Smart Washing Machine';
  }
  if (model.startsWith('QN')) return 'QLED TV';
  return 'Appliance';
};

const ManualScreen: React.FC = () => {
  const { t, i18n } = useTranslation();
  const { categoryId } = useParams<{ categoryId: string }>();
  const [manuals, setManuals] = useState<ManualMetadata[]>([]);
  const [cachedManuals, setCachedManuals] = useState<Set<string>>(new Set());
  const [loading, setLoading] = useState(true);
  const [uploadingManual, setUploadingManual] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [uploadProgress, setUploadProgress] = useState(0);
  const navigate = useNavigate();

  // Load cached manuals from the server
  useEffect(() => {
    const loadCachedManuals = async () => {
      try {
        const files = await apiService.getFiles();
        const cachedSet = new Set<string>();
        files.forEach(file => {
          if (file.brand && file.model) {
            cachedSet.add(`${file.brand}-${file.model}`);
          }
        });
        setCachedManuals(cachedSet);
      } catch (error) {
        console.error('Failed to load cached manuals:', error);
      }
    };

    loadCachedManuals();
  }, []);

  useEffect(() => {
    let mockManuals: ManualMetadata[];
    
    if (categoryId === 'home_appliances') {
      mockManuals = Object.entries(washingMachineMappings).map(([model, mapping]) => ({
        brand: 'Samsung',
        model: model as keyof typeof washingMachineMappings,
        product_type: getProductType(model),
        year: '2023',
        language: mapping.languages[0]
      }));

      mockManuals.sort((a, b) => {
        const modelA = a.model || '';
        const modelB = b.model || '';
        const typeA = a.product_type || '';
        const typeB = b.product_type || '';
        
        if (typeA === typeB) {
          return modelA.localeCompare(modelB);
        }
        return typeA.localeCompare(typeB);
      });
    } else {
      mockManuals = [
        {
          brand: 'Samsung',
          model: 'QN65Q80B',
          product_type: categoryId?.replace(/_/g, ' '),
          year: '2023',
          language: 'en',
        },
        {
          brand: 'Samsung',
          model: 'QN75QN90B',
          product_type: categoryId?.replace(/_/g, ' '),
          year: '2023',
          language: 'en',
        },
        {
          brand: 'Samsung',
          model: 'QN85QN95B',
          product_type: categoryId?.replace(/_/g, ' '),
          year: '2023',
          language: 'en',
        },
      ];
    }

    setTimeout(() => {
      setManuals(mockManuals);
      setLoading(false);
    }, 1000);
  }, [categoryId]);

  const handleManualSelect = async (manual: ManualMetadata) => {
    const model = manual.model as keyof typeof washingMachineMappings;
    const mapping = washingMachineMappings[model];
    
    if (mapping) {
      try {
        // Get the current language or fallback to English
        const currentLanguage = i18n.language;
        const selectedLanguage = mapping.languages.includes(currentLanguage) ? currentLanguage : 'en';
        
        // Check if manual is already cached
        const manualKey = `${manual.brand || 'Samsung'}-${model}`;
        const isCached = cachedManuals.has(manualKey);
        
        if (isCached) {
          // Navigate directly to chat if manual is already cached
          navigate(`/chat/${selectedLanguage}`, {
            state: {
              manual: {
                ...manual,
                pdfPath: mapping.pdfPath,
                language: selectedLanguage,
                cached: true
              }
            }
          });
          return;
        }
        
        setUploadingManual(model);
        setError(null);
        setUploadProgress(0);
        
        // Start progress simulation
        const progressInterval = setInterval(() => {
          setUploadProgress(prev => {
            if (prev >= 90) {
              clearInterval(progressInterval);
              return 90;
            }
            return prev + 10;
          });
        }, 300);

        // Fetch the PDF file from the public directory
        const pdfResponse = await fetch(mapping.pdfPath);
        if (!pdfResponse.ok) {
          throw new Error(`Failed to fetch manual PDF: ${pdfResponse.status} ${pdfResponse.statusText}`);
        }
        
        // Verify content type
        const contentType = pdfResponse.headers.get('content-type');
        if (!contentType || !contentType.includes('application/pdf')) {
          console.warn(`Expected PDF but got content-type: ${contentType}`);
          // Continue anyway, but log the warning
        }
        
        const pdfBlob = await pdfResponse.blob();
        
        // Verify blob size
        if (pdfBlob.size === 0) {
          throw new Error('PDF file is empty');
        }
        
        // Create File object with proper name
        const fileName = `${model}_${selectedLanguage}.pdf`;
        const file = new File([pdfBlob], fileName, { type: 'application/pdf' });
        
        // Upload the PDF to the server with metadata
        const uploadResponse = await apiService.uploadFile(file, {
          brand: manual.brand || 'Samsung',
          model: model,
          language: selectedLanguage,
          product_type: manual.product_type || getProductType(model),
          year: manual.year || '2023'
        });
        
        // Update cached manuals set
        setCachedManuals(prev => new Set(prev).add(manualKey));
        
        // Complete the progress bar
        clearInterval(progressInterval);
        setUploadProgress(100);
        
        // Navigate to chat interface after a brief delay to show completion
        setTimeout(() => {
          navigate(`/chat/${selectedLanguage}`, {
            state: {
              manual: {
                ...manual,
                pdfPath: mapping.pdfPath,
                language: selectedLanguage,
                file_id: uploadResponse.file_id
              }
            }
          });
        }, 500);

      } catch (error) {
        console.error('Error uploading manual:', error);
        setError(t('notifications.uploadError'));
        setUploadProgress(0);
      } finally {
        setTimeout(() => {
          setUploadingManual(null);
          setUploadProgress(0);
        }, 500);
      }
    }
  };

  const handleCloseError = () => {
    setError(null);
  };

  if (loading) {
    return (
      <LoadingContainer>
        <CircularProgress />
      </LoadingContainer>
    );
  }

  return (
    <PageContainer>
      <Container maxWidth="lg">
        <Typography variant="h4" gutterBottom>
          {t(`categories.${categoryId}`)}
        </Typography>
        <Typography variant="subtitle1" color="textSecondary" gutterBottom>
          {t(`categories.${categoryId}_desc`)}
        </Typography>

        {uploadProgress > 0 && (
          <Box sx={{ width: '100%', mb: 2, position: 'relative' }}>
            <LinearProgress 
              variant="determinate" 
              value={uploadProgress} 
              color="primary" 
              sx={{ height: 4 }}
            />
            <Typography 
              variant="caption" 
              sx={{ 
                position: 'absolute', 
                top: '50%', 
                left: '50%', 
                transform: 'translate(-50%, -50%)',
                color: 'text.primary'
              }}
            >
              {`${Math.round(uploadProgress)}%`}
            </Typography>
          </Box>
        )}

        <Box 
          sx={{ 
            display: 'grid',
            gridTemplateColumns: {
              xs: '1fr',
              sm: 'repeat(2, 1fr)',
              md: 'repeat(3, 1fr)',
              lg: 'repeat(4, 1fr)'
            },
            gap: 3,
            mt: 3
          }}
        >
          {manuals.map((manual, index) => {
            const model = manual.model as keyof typeof washingMachineMappings;
            const mapping = washingMachineMappings[model];
            const isUploading = uploadingManual === model;
            const manualKey = `${manual.brand || 'Samsung'}-${model}`;
            const isCached = cachedManuals.has(manualKey);
            
            return (
              <ManualCard key={index}>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', mb: 1 }}>
                  <Typography variant="h6" gutterBottom>
                    {manual.brand} {manual.model}
                  </Typography>
                </Box>
                <Typography variant="body2" color="textSecondary" paragraph>
                  {manual.product_type}
                </Typography>
                <Typography variant="body2" color="textSecondary">
                  Year: {manual.year}
                </Typography>
                {mapping && (
                  <Typography variant="body2" color="textSecondary" sx={{ mt: 1 }}>
                    Languages: {mapping.languages.join(', ').toUpperCase()}
                  </Typography>
                )}
                <Box sx={{ flexGrow: 1 }} />
                <Button
                  variant="contained"
                  color="primary"
                  fullWidth
                  sx={{ mt: 2 }}
                  onClick={() => handleManualSelect(manual)}
                  disabled={!mapping || isUploading}
                >
                  {isUploading ? (
                    <CircularProgress size={24} color="inherit" />
                  ) : isCached ? (
                    'Open Chat'
                  ) : mapping ? (
                    t('productDetails.availableManuals')
                  ) : (
                    t('productDetails.unavailable')
                  )}
                </Button>
              </ManualCard>
            );
          })}
        </Box>
      </Container>
      
      <Snackbar 
        open={!!error} 
        autoHideDuration={6000} 
        onClose={handleCloseError}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'center' }}
      >
        <Alert onClose={handleCloseError} severity="error" sx={{ width: '100%' }}>
          {error}
        </Alert>
      </Snackbar>
    </PageContainer>
  );
};

export default ManualScreen; 