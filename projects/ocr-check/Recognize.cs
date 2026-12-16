using System;
using System.IO;
using System.Text;
using System.Linq;
using System.Threading;
using System.Web.Script.Serialization;
using Windows.Foundation;
using Windows.Globalization;
using Windows.Graphics.Imaging;
using Windows.Media.Ocr;
using Windows.Storage;

// Pass only a local image path. Return unmodified OCR words and pixel boxes.
class Recognize
{
    static T Complete<T>(IAsyncOperation<T> operation)
    {
        while (operation.Status == AsyncStatus.Started) Thread.Sleep(10);
        if (operation.Status == AsyncStatus.Error) throw operation.ErrorCode;
        if (operation.Status != AsyncStatus.Completed) throw new OperationCanceledException();
        return operation.GetResults();
    }

    static void Main(string[] args)
    {
        var engine = OcrEngine.TryCreateFromLanguage(new Language("en-US"));
        if (engine == null) throw new Exception("Windows OCR for English (US) is absent.");
        var file = Complete(StorageFile.GetFileFromPathAsync(Path.GetFullPath(args[0])));
        using (var stream = Complete(file.OpenAsync(FileAccessMode.Read)))
        {
            var decoder = Complete(BitmapDecoder.CreateAsync(stream));
            using (var bitmap = Complete(decoder.GetSoftwareBitmapAsync()))
            {
                var result = Complete(engine.RecognizeAsync(bitmap));
                var words = result.Lines.SelectMany(line => line.Words).Select(w => new {
                    text = w.Text,
                    x = w.BoundingRect.X, y = w.BoundingRect.Y,
                    width = w.BoundingRect.Width, height = w.BoundingRect.Height
                }).ToArray();
                Console.OutputEncoding = new UTF8Encoding(false);
                Console.WriteLine(new JavaScriptSerializer().Serialize(new {
                    engine = "Windows.Media.Ocr.OcrEngine",
                    language = engine.RecognizerLanguage.LanguageTag, words = words
                }));
            }
        }
    }
}
